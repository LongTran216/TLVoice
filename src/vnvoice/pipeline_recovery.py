"""RC149: one bounded optional recovery queue after primary ASR.
VAD is evidence, not proof. Unchecked regions are retained in the report.
"""
import math
from collections import OrderedDict
import hashlib
import wave
from time import perf_counter
from .asr_recovery import gaps, _norm, _shift, _timing_agreement
from .recognition_agreement import rows_agree, row_text_agrees, text_agrees, joined_text
from .adaptive_asr import suspicious, confidence_score
from .speech_first import uncovered, union, RATE
from .asr_checkpoint import load_stage, save_stage
from .recovery_cost import RecoveryCost
from .recovery_decision import compare_existing, timing_review


def recover_selectively(model, wav, rows, language, duration, opts, spans, *, cancel=None,
                        progress=None, hints=None, pending=None, checkpoint=None, inference=None, visual_evidence=None, high_recall=False, adaptive_gaps=False, internal_audit=False, omission_preflight=False, contextual_native_retry=False, context_boundary_guard=False):
    from contextlib import nullcontext
    from .inference_director import BudgetExhausted
    import numpy as np
    from .speech_preprocessing import conservative_gain
    from .background_intelligence import profile, speech_band_view
    from .acoustic_recovery_views import AcousticViews, row_pcm_conflicts, counters
    output=list(rows)
    # Decode options are fixed for this task, including during progress callbacks.
    opts = dict(opts)
    hints = dict(hints or {})
    from bisect import bisect_right
    # Original occupied intervals stay protected even if a retry shortens a row.
    from .interval_geometry import OccupiedIndex
    occupied=OccupiedIndex((s.start,s.end) for s in rows if math.isfinite(s.start) and math.isfinite(s.end) and s.end>s.start)
    def overlaps_existing(s):
        return occupied.overlaps(s.start,s.end)
    limit=min(120, max(2, math.ceil(duration/60)*4))
    seconds_limit=max(4., min(180., duration*.25))
    wall_limit=max(10., min(180., duration*.5))
    if high_recall:
        limit=min(180,limit*2)
        seconds_limit=min(240.,seconds_limit*2)
        wall_limit=min(240.,wall_limit*2)
    acoustic=counters()
    report=dict(policy='rc149-single-recovery-queue', selective=True, scanned=0, recovered=0,
                unresolved=[], uncertain_existing=[], possible_omissions=[], deferred_confident=[],
                digital_silence_skipped=[], skipped_no_vad=[], cache_hits=0, memory_hits=0,
                decode_calls=0, decoded_seconds=0., whisper_inference_seconds=0.,
                call_limit=limit, audio_seconds_limit=seconds_limit, wall_seconds_limit=wall_limit,
                empty_windows=0, deferred=0, early_exit=0, contextual_calls=0, high_recall=high_recall, empty_retries=0,
                third_pass=0, stereo_passes=0, completeness_checked=0, completeness_unverified=0, completeness_planned=0, completeness_deferred=0, timing_review_candidates=[], omission_timing_conflicts=0)
    if adaptive_gaps: report['acoustic_view_routing']=acoustic
    def check():
        if cancel is not None and cancel.is_set(): raise InterruptedError('Đã hủy kiểm chứng')
    def defer(lo,hi,reason,**extra):
        report['unresolved'].append(dict(start=lo,end=hi,reason=reason,**extra))
        report['deferred']+=1
    def handoff_unchecked_gap(lo, hi, kind):
        # A local Whisper budget denial is not negative speech evidence.
        # The independent verifier still owns its own selection and shared cap.
        if adaptive_gaps and kind == 'gap' and pending is not None:
            pending.append((lo, hi, []))
            report['budget_gap_handoffs'] = report.get('budget_gap_handoffs', 0) + 1
    def structural(items,length):
        return bool(items) and all(0<=s.start<s.end<=length+.001 for s in items) and all(a.end<=b.start for a,b in zip(items,items[1:]))
    def reliable(s):
        return not suspicious(s) and confidence_score(s)>=-.8 and getattr(s,"no_speech_prob",1)<.45 and bool(_norm(s.text))
    def valid(items,length):
        from .asr_word_evidence import valid_word_evidence
        return structural(items,length) and all(reliable(s) and valid_word_evidence(s,length)
             and all(s.start<=w.start<w.end<=s.end for w in (getattr(s,'words',None) or [])) for s in items)
    def shifted(s,lo,hi):
        return _shift(s,start=s.start+lo,end=min(hi,s.end+lo),words=[_shift(w,start=w.start+lo,end=min(hi,w.end+lo)) for w in (getattr(s,'words',None) or []) if 0<=w.start<w.end<=hi-lo])
    check()
    # Only VAD-supported holes enter automatic recovery. Record all other holes
    # as unverified, not as confirmed silence. No minimum-length pruning of rows.
    spans=union(spans or [])
    all_holes=uncovered(spans,rows,minimum=1)
    from .short_gap_asr import short_contexts, project_native_words
    short=short_contexts(all_holes,round(duration*RATE)) if high_recall and adaptive_gaps else {}
    holes=[(a,b) for a,b in all_holes if b-a>=RATE//5 and (a,b) not in short]
    report.update(contextual_native_retry_enabled=bool(contextual_native_retry),context_native_candidates=0,context_native_recovered=0,context_native_unconfirmed=0)
    report.update(context_boundary_guard_enabled=bool(context_boundary_guard),context_boundary_checked=0,
                  context_boundary_conflicts=0,context_boundary_skipped_confirmations=0,
                  context_boundary_avoided_audio_seconds=0.)
    boundary_guard=None
    if context_boundary_guard and contextual_native_retry and high_recall and adaptive_gaps:
        from .context_boundary_guard import BoundaryGuard
        boundary_guard=BoundaryGuard(rows,cancel=cancel)
    report['deferred_short_vad']=[dict(start=a/RATE,end=b/RATE) for a,b in all_holes if b-a<RATE//5 and (a,b) not in short]
    if short:
        report.update(short_context_cores=len(short),short_context_windows=len(set(short.values())),
                      short_context_checked=0,short_context_recovered=0,short_context_deferred=0,short_context_residual_vad=[])
    # Report uncovered portions even when only part of a gap has VAD support.
    # Use the actual VAD spans, not just the scheduled (>=200 ms) regions.
    ends=[b for a,b in spans]
    for lo,hi in gaps(rows,duration,.18):
        check()
        a,b=round(lo*RATE),round(hi*RATE)
        i=bisect_right(ends,a)
        cursor=a
        while i<len(spans) and spans[i][0]<b:
            x,y=spans[i]
            if x>cursor:
                report['skipped_no_vad'].append(dict(start=cursor/RATE,end=min(x,b)/RATE))
            cursor=max(cursor,y)
            if cursor>=b: break
            i+=1
        if cursor<b:
            report['skipped_no_vad'].append(dict(start=cursor/RATE,end=b/RATE))
    jobs=[]
    report["visual_corroborated"]=[]
    from .smart_hybrid import corroborated, VisualIndex
    visual_index = VisualIndex(visual_evidence) if visual_evidence else None
    for a,b in holes:
        while a<b:
            end=min(b,a+12*RATE)
            jobs.append(('gap',a/RATE,end/RATE,None)); a=end
    for a,b in short:jobs.append(('context-gap',a/RATE,b/RATE,None))
    # Missing speech gets first priority. Each suspicious existing row is handled
    # once here, instead of retry + completeness + filtered sentence audit.
    from .completeness_asr import internal_speech_gap, missing_parts, INSERTION_POLICY
    from .omission_evidence import POLICY as NATIVE_INSERTION_POLICY, verify_insertion, native_preflight
    report.update(omission_policy=INSERTION_POLICY, native_insertion_policy=NATIVE_INSERTION_POLICY, completeness_same_text_unconfirmed=0, native_insertion_confirmed=0, native_insertion_review_only=0, omission_preflight_enabled=bool(omission_preflight), omission_preflight_skipped_confirmations=0, omission_preflight_avoided_audio_seconds=0.)
    from .multi_evidence_recognition import lexical_risk
    report['multi_evidence_lexical_targets']=[]
    for i,s in enumerate(rows):
        eligible=0<=s.start<s.end<=duration and .3<=s.end-s.start<=25
        omission=(high_recall or (internal_audit and not suspicious(s))) and eligible and s.end-s.start<=12 and internal_speech_gap(s,spans,minimum=.20)
        if omission:
            jobs.append(('omission',s.start,s.end,i)); report['completeness_planned']+=1
        elif eligible:
            suspect=suspicious(s)
            if not suspect:
                risk=lexical_risk(s,language) if adaptive_gaps and high_recall else ()
                if not risk:continue
                report['multi_evidence_lexical_targets'].append(dict(start=s.start,end=s.end,reasons=risk))
            if visual_index is not None and corroborated(s,visual_index):
                report['visual_corroborated'].append(dict(start=s.start,end=s.end,reason='strong_exact_visual_match'))
            else: jobs.append(('row',s.start,s.end,i))
    report['planned_regions']=len(jobs)
    if adaptive_gaps:
        # Demand-based local budget, bounded by the existing task-wide director.
        # Reserve room for confirmation, not an unlimited retry loop.
        gap_jobs=[j for j in jobs if j[0]=='gap']
        demand_calls=3*len(gap_jobs)+2*(len(jobs)-len(gap_jobs)-len(short))+2*len(set(short.values()))
        demand_audio=sum(3*(j[2]-j[1])+1.2 if j[0]=='gap' else 2*(j[2]-j[1]) for j in jobs if j[0]!='context-gap')+sum(2*(y-x)/RATE for x,y in set(short.values()))
        # Native projected recovery may require TWO padded context views.
        # Account for the real window extent, not just a single retry padding.
        if contextual_native_retry and context_boundary_guard:
            demand_audio+=sum(max(0.,min(duration,j[2]+.6)-max(0.,j[1]-.6)-(j[2]-j[1]))
                              for j in gap_jobs if .6<=j[2]-j[1]<=2.)

        baseline=(limit,seconds_limit,wall_limit)
        shared=getattr(inference,'report',{})
        def remaining(key,used,ceiling):
            cap=shared.get(key)
            return max(0,min(ceiling,cap-shared.get(used,0))) if cap is not None else ceiling
        limit=int(min(max(limit,demand_calls),remaining('call_limit','calls',180)))
        seconds_limit=min(max(seconds_limit,demand_audio),remaining('audio_limit','audio_seconds',240.))
        wall_limit=min(max(wall_limit, min(240., demand_audio*2)),remaining('time_limit','elapsed_seconds',240.))
        report.update(call_limit=limit,audio_seconds_limit=seconds_limit,wall_seconds_limit=wall_limit,
                      adaptive_budget={'baseline_calls':baseline[0],'baseline_audio_seconds':baseline[1],
                      'baseline_wall_seconds':baseline[2],'gap_jobs':len(gap_jobs),'demand_calls':demand_calls,
                      'demand_audio_seconds':round(demand_audio,3)},context_retry_calls=0)

    # Preserve gap priority; in standard mode, do not displace established
    # low-confidence retries with newly eligible internal-gap audits.
    def job_priority(job, acoustic_penalty=0):
        kind, lo, hi, index = job
        if kind == 'context-gap':
            # Long/ordinary uncovered speech and existing weak cues keep priority.
            return (3, 0, lo, hi-lo)
        if kind == 'gap':
            return (0, acoustic_penalty, hi-lo, lo)
        if kind == 'omission' and not high_recall and not suspicious(rows[index]):
            # These audits require two passes to produce an actionable proposal.
            # Prefer shorter cues so a long cue cannot consume confirmation budget
            # ahead of a cheaper eligible cue. Weak-row priority is unchanged.
            return (2, 0, hi-lo, lo)
        return (1, 0, confidence_score(rows[index]), lo)
    jobs.sort(key=job_priority)
    memory = OrderedDict()  # task-local, exact signal and decoding settings
    # Adaptive mode additionally remembers reliable relative-time results by
    # actual decoder input (not timeline location or descriptive view name).
    exact_memory = OrderedDict()
    if adaptive_gaps:
        report.update(exact_input_hits=0, exact_input_saved_seconds=0., pcm_confirmation_skipped=0, pcm_confirmation_avoided_seconds=0.)
    cost = RecoveryCost()
    if adaptive_gaps:
        report["predicted_budget_denials"] = []
    with wave.open(str(wav),'rb') as f:
        if (f.getframerate(),f.getnchannels(),f.getsampwidth())!=(RATE,1,2): raise ValueError('PCM không hợp lệ')
        def cache_key(audio,lo,hi,view,beam):
            stage=f'rc149-{round(lo*RATE)}-{round(hi*RATE)}-{view}-{beam}'
            key = (stage, hashlib.sha256(memoryview(np.ascontiguousarray(audio)).cast('B')).digest())
            return stage, key
        def cached_result(stage,key,lo,hi):
            if key in memory:
                return ('memory_hits', list(memory[key]))
            cached=load_stage(checkpoint,stage,hi-lo,upstream=key[1].hex())
            if cached is not None and cached[1]==language:
                if adaptive_gaps and not valid(cached[0],hi-lo):
                    acoustic['stale_weak_checkpoint_rejected']+=1
                    return None
                return ('cache_hits', list(cached[0]))
            return None
        def decode(audio,lo,hi,view,beam, *, prefetched=None):
            check()
            stage,key=cache_key(audio,lo,hi,view,beam)
            def remember(items):
                memory[key] = tuple(items)
                memory.move_to_end(key)
                if len(memory) > 32:
                    memory.popitem(last=False)
                return list(items)
            exact_key = (beam, key[1])
            def remember_exact(items):
                # Empty and weak results are not portable negative evidence.
                if adaptive_gaps and valid(items, len(audio)/RATE):
                    exact_memory[exact_key] = tuple(items)
                    exact_memory.move_to_end(exact_key)
                    if len(exact_memory) > 32:
                        exact_memory.popitem(last=False)
            cached=prefetched if prefetched is not None else cached_result(stage,key,lo,hi)
            if cached is not None:
                counter, items = cached
                check()
                report[counter]+=1
                remember_exact(items)
                return remember(items)
            if adaptive_gaps and exact_key in exact_memory:
                check()
                items = list(exact_memory[exact_key])
                exact_memory.move_to_end(exact_key)
                report["exact_input_hits"] += 1
                report["exact_input_saved_seconds"] += len(audio)/RATE
                # Maintain the existing location-specific disk checkpoint.
                save_stage(checkpoint,stage,items,language,hi-lo,upstream=key[1].hex())
                check()
                return remember(items)
            if (report['decode_calls']>=limit or report['decoded_seconds']+len(audio)/RATE>seconds_limit or report['whisper_inference_seconds']>=wall_limit): return None
            if adaptive_gaps:
                estimate = cost.lower_estimate(len(audio)/RATE, beam)
                remaining_wall = wall_limit - report['whisper_inference_seconds']
                shared = getattr(inference, 'report', {})
                if shared.get('time_limit') is not None:
                    remaining_wall = min(remaining_wall, shared['time_limit']-shared.get('elapsed_seconds',0.))
                if estimate is not None and estimate > remaining_wall:
                    report['predicted_budget_denials'].append(dict(start=lo,end=hi,view=view,beam=beam,
                        estimated_seconds=round(estimate,3),remaining_seconds=round(remaining_wall,3)))
                    return None
            try:
                with inference.attempt('whisper_recovery',len(audio)/RATE) if inference is not None else nullcontext():
                    check()
                    report['decode_calls']+=1; report['decoded_seconds']+=len(audio)/RATE
                    start=perf_counter()
                    try:
                        result,_=model.transcribe(audio,language=language,beam_size=beam,vad_filter=False,word_timestamps=True,temperature=0.,condition_on_previous_text=False,**(hints or {}))
                        out=[]
                        for s in result:
                            check()
                            if s.text.strip(): out.append(s)
                    finally:
                        elapsed=perf_counter()-start
                        report['whisper_inference_seconds']+=elapsed
                    if adaptive_gaps: cost.observe(len(audio)/RATE,beam,elapsed)
            except BudgetExhausted:
                return None
            check()
            if not adaptive_gaps or valid(out,len(audio)/RATE):
                save_stage(checkpoint,stage,out,language,hi-lo,upstream=key[1].hex())
            elif checkpoint is not None:
                acoustic['weak_checkpoint_not_saved']+=1
            check()
            remember_exact(out)
            return remember(out)
        if adaptive_gaps:
            # Cheap bounded spectral triage, never a speech/non-speech gate.
            # Preserve short and quiet candidates; only demote sustained
            # out-of-band dominance, and keep all jobs in the queue.
            priorities={}
            gap_jobs=[j for j in jobs if j[0]=='gap']
            if len(gap_jobs)<=512:
                for job in gap_jobs:
                    check()
                    _,lo,hi,_=job
                    a=max(0,round(lo*RATE)); b=min(f.getnframes(),round(hi*RATE))
                    width=min(640,b-a)
                    if width<640: continue
                    evidence=[]
                    for pos in sorted({a,(a+b-width)//2,b-width}):
                        f.setpos(pos)
                        sample=np.frombuffer(f.readframes(width),dtype='<i2').astype(np.float32)/32768
                        if len(sample)==width: evidence.append(profile(sample))
                    if len(evidence)>=2 and all(e['kind']=='out_of_band' for e in evidence):
                        priorities[job]=1
                jobs.sort(key=lambda j:job_priority(j, priorities.get(j,0)))
            report['acoustic_triage']={'sampled_regions':len(gap_jobs) if len(gap_jobs)<=512 else 0,
                                      'deprioritized_regions':len(priorities), 'skipped_large_queue':len(gap_jobs)>512}
            report['weak_context_retries']=0
            report['partial_gap_followups']=0
            report['partial_gap_remaining']=0
            report['followup_no_material_gain']=0
            report['partial_agreement_rows']=0
            report['internal_timing_conflicts']=0
            report['weak_confirmation_salvaged_rows']=0
        followups=set()
        original_job_count=len(jobs)
        progress_total=max(1,original_job_count)
        progress_done=0
        for n,(kind,lo,hi,index) in enumerate(jobs):
            check()
            if progress:
                progress_done=max(progress_done,min(progress_total-1,int(n*progress_total/max(1,len(jobs)))))
                progress(progress_done,progress_total,f'Kiểm chứng chọn lọc {n+1}/{len(jobs)} · {lo:.2f}–{hi:.2f}s · {report["decode_calls"]}/{limit} lượt Whisper')
            check()
            a=max(0,round(lo*RATE)); b=min(f.getnframes(),round(hi*RATE)); lo=a/RATE; hi=b/RATE
            if b<=a: continue
            f.setpos(a); audio=np.frombuffer(f.readframes(b-a),dtype='<i2').astype(np.float32)/32768
            if len(audio)!=b-a: raise ValueError('PCM bị cắt cụt')
            if not np.any(audio):
                report['digital_silence_skipped'].append(dict(start=lo,end=hi))
                if adaptive_gaps: defer(lo,hi,'vad_pcm_zero_conflict',kind=kind)
                continue

            seen_pcm_conflicts=set()
            def audible_additions(items):
                if not adaptive_gaps: return items
                kept=[]
                for item in items:
                    conflicts=row_pcm_conflicts(audio,item,lo)
                    if not conflicts: kept.append(item)
                    else:
                        identity=(round(item.start*RATE),round(item.end*RATE),item.text)
                        if identity in seen_pcm_conflicts:continue
                        seen_pcm_conflicts.add(identity)
                        acoustic['silent_rows_rejected']+=1
                        for x,y in conflicts:
                            if len(acoustic['silent_row_regions'])<256:
                                acoustic['silent_row_regions'].append(dict(start=x,end=y))
                            defer(x,y,'candidate_pcm_zero',kind=kind)
                return kept

            report['scanned']+=1
            if kind=='context-gap':
                # Decode bounded context once per view even when several short
                # VAD cores share it. The cache key is exact PCM + context.
                left,right=short[a,b]
                f.setpos(left)
                context=np.frombuffer(f.readframes(right-left),dtype='<i2').astype(np.float32)/32768
                if len(context)!=right-left:raise ValueError('PCM bị cắt cụt')
                l,h=(a-left)/RATE,(b-left)/RATE
                first=decode(context,left/RATE,right/RATE,'rc1067-short-context-raw',min(5,max(3,opts['beam_size'])))
                x=project_native_words(first,l,h) if first is not None else None
                if first is not None:report['short_context_checked']+=1
                y=None;second=None
                confirm_needed=bool(x) and valid(x,hi-lo+1e-9)
                if confirm_needed and any(row_pcm_conflicts(audio,t,0.) for t in x):
                    audible_additions([shifted(t,lo,hi) for t in x])
                    report['pcm_confirmation_skipped']+=1
                    report['pcm_confirmation_avoided_seconds']+=(right-left)/RATE
                    confirm_needed=False
                if confirm_needed:
                    second=decode(conservative_gain(context),left/RATE,right/RATE,'rc1067-short-context-gain',min(10,max(6,opts['beam_size']+2)))
                    y=project_native_words(second,l,h) if second is not None else None
                if x and y and valid(x,hi-lo+1e-9) and valid(y,hi-lo+1e-9) and rows_agree(x,y) and _timing_agreement(x,y,tolerance=.08) and not any(row_pcm_conflicts(audio,t,0.) for t in y):
                    additions=[_shift(t,start=t.start+lo,end=t.end+lo,
                                     words=[_shift(w,start=w.start+lo,end=w.end+lo) for w in t.words]) for t in x]
                    additions=audible_additions(additions)
                    if additions and all(lo<=t.start<t.end<=hi+1e-9 and not overlaps_existing(t) for t in additions):
                        output.extend(additions)
                        for t in additions:occupied.add(t.start,t.end)
                        report['recovered']+=len(additions);report['short_context_recovered']+=len(additions)
                        # Native accepted words need not cover the whole VAD
                        # core. Large residuals stay actionable; smaller tails
                        # are observed but never represented as missing words.
                        from .short_gap_asr import MINIMUM
                        for ra,rb in uncovered([(a,b)],additions,minimum=1):
                            record=dict(start=ra/RATE,end=rb/RATE)
                            report['short_context_residual_vad'].append(record)
                            if rb-ra>=MINIMUM:
                                defer(record['start'],record['end'],'short_context_partial_coverage',kind=kind)
                                if pending is not None:pending.append((record['start'],record['end'],[]))
                        continue
                budget_denied=first is None or (confirm_needed and second is None)
                report['short_context_deferred']+=1
                defer(lo,hi,'inference_budget' if budget_denied else 'short_context_unconfirmed',kind=kind)
                # Independent verifier may discover text, but cannot publish
                # without its existing evidence/overlap checks.
                if pending is not None:pending.append((lo,hi,[]))
                continue
            # Avoid preparing full-length filtered/stereo copies. Choose one local
            # view based on acoustic evidence, preserve original sample coordinates.
            views=AcousticViews(audio,acoustic) if adaptive_gaps else None
            if views is not None:
                first,first_view=views.first()
            else:
                filtered=profile(audio)['kind']=='out_of_band'
                first=conservative_gain(speech_band_view(audio) if filtered else audio)
                first_view='band-gain' if filtered else 'gain'
            beam=min(4,max(2,opts['beam_size']))
            prefetched_first=prefetched_second=None
            # A standard gap requires two agreeing views. High-recall gaps may
            # hand off partial evidence, so preserve their existing policy.
            if kind=='gap' and not high_recall and not adaptive_gaps and getattr(inference,'report',{}).get('selective'):
                shared=inference.report
                seconds=len(audio)/RATE
                available_calls=min(limit-report['decode_calls'],shared['call_limit']-shared['calls'])
                available_audio=min(seconds_limit-report['decoded_seconds'],inference.remaining_audio())
                if available_calls<2 or available_audio<2*seconds:
                    distinct=not np.array_equal(first,audio)
                    second=audio if distinct else speech_band_view(audio)
                    second_view='raw' if distinct else 'band'
                    stage,key=cache_key(first,lo,hi,first_view,beam)
                    prefetched_first=cached_result(stage,key,lo,hi)
                    stage,key=cache_key(second,lo,hi,second_view,min(5,beam+1))
                    prefetched_second=cached_result(stage,key,lo,hi)
                    needed=int(prefetched_first is None)+int(prefetched_second is None)
                    if needed>0 and (available_calls<needed or available_audio<needed*seconds or report['whisper_inference_seconds']>=wall_limit):
                        report['pair_budget_deferred']=report.get('pair_budget_deferred',0)+1
                        defer(lo,hi,'inference_budget',kind=kind)
                        continue
            x=decode(first,lo,hi,first_view,beam,prefetched=prefetched_first)
            if x is None:
                if kind=='omission': report['completeness_deferred']+=1
                defer(lo,hi,'inference_budget',kind=kind)
                handoff_unchecked_gap(lo,hi,kind)
                continue
            if kind=='omission':
                old=rows[index]; report['completeness_checked']+=1
                tx=joined_text(x)
                missing=missing_parts(old.text,tx) if valid(x,hi-lo) else []
                if missing:
                    if omission_preflight:
                        admissible,status=native_preflight(old,x,lo,spans)
                        if not admissible:
                            # Preserve the one-view suggestion and its failure
                            # reason. A second view cannot satisfy a mandatory
                            # first-view condition; reserve the budget for a
                            # later cue. Never count this as agreed content.
                            report['possible_omissions'].append(dict(start=lo,end=hi,original=old.text,candidate=tx,missing=missing,reason='single_view_native_unconfirmed',native_anchor_status=status,native_anchors=[],verification_views=1))
                            report['native_insertion_review_only']+=1
                            report['omission_preflight_skipped_confirmations']+=1
                            report['omission_preflight_avoided_audio_seconds']+=hi-lo
                            continue
                    if views is not None:
                        second,view=views.confirm(first)
                        distinct=view=='raw'
                    else:
                        distinct=not np.array_equal(first,audio)
                        second=audio if distinct else speech_band_view(audio)
                    y=decode(second,lo,hi,'omission-confirm-raw' if distinct else 'omission-confirm-band',min(10,max(6,opts['beam_size']+2)))
                    if y is None: report['completeness_deferred']+=1
                    if y is not None and valid(y,hi-lo) and rows_agree(x,y):
                        evidence,status=verify_insertion(old,x,y,lo,spans)
                        if evidence or _timing_agreement(x,y):
                            report['possible_omissions'].append(dict(start=lo,end=hi,original=old.text,candidate=tx,missing=missing,reason='contextual_insertion_agreement',native_anchor_status=status,native_anchors=evidence or []))
                            report['native_insertion_confirmed' if evidence else 'native_insertion_review_only']+=1
                            continue
                        report['omission_timing_conflicts']+=1
                # One agreeing transcription cannot resolve an acoustic hole.
                # Keep it visible for review; do not spend another call by default.
                same_text=valid(x,hi-lo) and row_text_agrees(x,old.text)
                if same_text: report['completeness_same_text_unconfirmed']+=1
                report['completeness_unverified']+=1
                report['uncertain_existing'].append(dict(start=lo,end=hi,original=old.text,candidate=tx,reason='internal_speech_gap_same_text_unconfirmed' if same_text else 'internal_speech_gap_unconfirmed'))
                continue
            if kind=='row':
                old=rows[index]
                if (len(x)==1 and valid(x,hi-lo) and (not adaptive_gaps or not row_pcm_conflicts(audio,x[0],0.)) and confidence_score(x[0])>=confidence_score(old)+.15
                        and text_agrees(x[0].text,old.text)):
                    decision=compare_existing(old,x,lo)
                    if decision=='timing_conflict':
                        # A stronger transcript alone does not authorize a large
                        # timecode change; use the existing alignment path.
                        report['timing_review_candidates'].append(timing_review(old,'retry_agrees_text_not_timing',x,lo))
                    elif decision=='agreement':
                        output[index]=shifted(x[0],lo,hi)
                    else:
                        report['uncertain_existing'].append(dict(start=lo,end=hi,original=old.text,candidate=x[0].text,reason='original_timing_unverified'))
                else: report['uncertain_existing'].append(dict(start=lo,end=hi,original=old.text,candidate=' '.join(t.text for t in x),reason='single_retry_unconfirmed'))
                continue
            weak_initial=bool(x) and not valid(x,hi-lo)
            if high_recall and (not x or (adaptive_gaps and weak_initial)):
                # A VAD-supported empty result is not evidence of silence.
                # Try raw PCM with stronger decoding; still require agreement below.
                if weak_initial: report['weak_context_retries']+=1
                else: report['empty_retries']+=1
                if adaptive_gaps:
                    # Longer windows already carry context; retain more around short speech.
                    padding=round((.6 if hi-lo<=2 else .4 if hi-lo<=6 else .25)*RATE)
                    left=max(0,a-padding); right=min(f.getnframes(),b+padding)
                    f.setpos(left)
                    context=np.frombuffer(f.readframes(right-left),dtype='<i2').astype(np.float32)/32768
                    if len(context)!=right-left: raise ValueError('PCM bị cắt cụt')
                    report['context_retry_calls']+=1
                    decoded=decode(context,left/RATE,right/RATE,'rc553-context-raw',min(8,max(6,opts['beam_size']+2)))
                    if decoded is None: retry=None
                    else:
                        # Only complete rows strictly inside the requested hole;
                        # never clip text or manufacture word timestamps.
                        offset=(a-left)/RATE
                        retry=[_shift(t,start=t.start-offset,end=t.end-offset,
                                      words=[_shift(w,start=w.start-offset,end=w.end-offset) for w in (getattr(t,'words',None) or [])])
                               for t in decoded if offset<=t.start<t.end<=(b-left)/RATE]
                else:
                    retry=decode(audio,lo,hi,'recall-empty-raw',min(8,max(6,opts['beam_size']+2)))
                # A contextual hypothesis can span an existing cue and the
                # missing speech. The old complete-row filter discarded it.
                # Only rescue native words fully contained in the core; use
                # an independently decoded padded view and strict timing.
                if (contextual_native_retry and adaptive_gaps and decoded is not None and not retry
                        and .6<=hi-lo<=2.0):
                    core=project_native_words(decoded,(a-left)/RATE,(b-left)/RATE)
                    if core and valid(core,hi-lo+1e-9):
                        if any(row_pcm_conflicts(audio,t,0.) for t in core):
                            audible_additions([shifted(t,lo,hi) for t in core])
                            report['pcm_confirmation_skipped']+=1
                            report['pcm_confirmation_avoided_seconds']+=(right-left)/RATE
                            defer(lo,hi,'candidate_pcm_preflight',kind=kind)
                            if pending is not None:pending.append((lo,hi,[]))
                            continue
                        report['context_native_candidates']+=1
                        if boundary_guard is not None:
                            evidence=boundary_guard.compare(decoded,left/RATE,right/RATE,lo,hi)
                            report['context_boundary_checked']+=1
                            if evidence['blocked']:
                                report['context_boundary_conflicts']+=1
                                report['context_boundary_skipped_confirmations']+=1
                                report['context_boundary_avoided_audio_seconds']+=(right-left)/RATE
                                report['context_native_unconfirmed']+=1
                                defer(lo,hi,'context_boundary_conflict',kind=kind,boundary=evidence)
                                if pending is not None:pending.append((lo,hi,[]))
                                continue
                        alt=decode(conservative_gain(context),left/RATE,right/RATE,
                                   'rc1070-context-gain',min(10,max(7,opts['beam_size']+3)))
                        other=project_native_words(alt,(a-left)/RATE,(b-left)/RATE) if alt is not None else None
                        if alt is not None and boundary_guard is not None:
                            evidence=boundary_guard.compare(alt,left/RATE,right/RATE,lo,hi)
                            if evidence['blocked']:
                                report['context_boundary_conflicts']+=1
                                report['context_native_unconfirmed']+=1
                                defer(lo,hi,'context_boundary_conflict',kind=kind,boundary=evidence)
                                if pending is not None:pending.append((lo,hi,[]))
                                continue
                        if (other and valid(other,hi-lo+1e-9) and rows_agree(core,other)
                                and _timing_agreement(core,other,tolerance=.08) and not any(row_pcm_conflicts(audio,t,0.) for t in other)):
                            additions=[_shift(t,start=t.start+lo,end=t.end+lo,
                                       words=[_shift(w,start=w.start+lo,end=w.end+lo) for w in t.words]) for t in core]
                            additions=audible_additions(additions)
                            if additions and all(lo<=t.start<t.end<=hi+1e-9 and not overlaps_existing(t) for t in additions):
                                output.extend(additions)
                                for t in additions:occupied.add(t.start,t.end)
                                report['recovered']+=len(additions)
                                report['context_native_recovered']+=len(additions)
                                for ra,rb in uncovered([(a,b)],additions,minimum=1):
                                    if rb-ra>=1920:
                                        defer(ra/RATE,rb/RATE,'context_native_partial_coverage',kind=kind)
                                        if pending is not None:pending.append((ra/RATE,rb/RATE,[]))
                                continue
                        report['context_native_unconfirmed']+=1
                        defer(lo,hi,'inference_budget' if alt is None else 'context_native_unconfirmed',kind=kind)
                        if pending is not None:pending.append((lo,hi,[]))
                        continue
                if retry is None:
                    defer(lo,hi,'inference_budget',kind=kind)
                    handoff_unchecked_gap(lo,hi,kind)
                    continue
                if retry:
                    x=retry
                    first=audio
            if not x:
                report['empty_windows']+=1; report['early_exit']+=1
                defer(lo,hi,'vad_supported_whisper_empty')
                if pending is not None: pending.append((lo,hi,[]))
                continue
            # Second pass only for a plausible candidate, and only on a genuinely
            # distinct signal or decoding setting. Agreement remains heuristic.
            if not valid(x,hi-lo):
                defer(lo,hi,'weak_candidate',original=' '.join(s.text for s in x))
                if adaptive_gaps and pending is not None: pending.append((lo,hi,[]))
                continue
            if adaptive_gaps and not audible_additions([shifted(t,lo,hi) for t in x]):
                # No first-view row can pass the source guard. A confirming
                # decode cannot repair that mandatory condition. Keep the
                # original window available to a DIFFERENT strategy.
                report['pcm_confirmation_skipped']+=1
                report['pcm_confirmation_avoided_seconds']+=hi-lo
                defer(lo,hi,'candidate_pcm_preflight',kind=kind)
                if pending is not None:pending.append((lo,hi,[]))
                continue
            second_beam=min(5,beam+1)
            if views is not None:
                second,second_view=views.confirm(first)
            else:
                distinct=not np.array_equal(first,audio)
                second=audio if distinct else speech_band_view(audio)
                second_view='raw' if distinct else 'band'
            y=decode(second,lo,hi,second_view,second_beam,prefetched=prefetched_second)
            if adaptive_gaps and y is not None and valid(y,hi-lo):
                audible_additions([shifted(t,lo,hi) for t in y])
            agree=(y is not None and valid(y,hi-lo) and (not adaptive_gaps or not any(row_pcm_conflicts(audio,t,0.) for t in y)) and rows_agree(x,y) and abs(x[0].start-y[0].start)<=.35 and abs(x[-1].end-y[-1].end)<=.35)
            timing_conflict=agree and not _timing_agreement(x,y)
            if timing_conflict:
                agree=False
                report['internal_timing_conflicts']=report.get('internal_timing_conflicts',0)+1
            confirmed=x if agree else []
            partial_agreement=False
            if adaptive_gaps and y is not None and valid(x,hi-lo) and structural(y,hi-lo):
                # Whole-window text agreement can hide mismatched internal timestamps.
                # Compare individual rows whenever both views use the same boundaries
                # count; for differing segmentation retain full agreement only if each
                # row is substantially covered by the other view's actual intervals.
                def covers(items, other):
                    return all(sum(max(0.,min(t.end,u.end)-max(t.start,u.start)) for u in other)
                               >= .8*(t.end-t.start) for t in items)
                comparable=(len(x)==len(y) and all(text_agrees(t.text,u.text) for t,u in zip(x,y)))
                timing_ok=not comparable or all(abs(t.start-u.start)<=.35 and abs(t.end-u.end)<=.35
                                                for t,u in zip(x,y))
                if agree and (not timing_ok or not covers(x,y) or not covers(y,x)):
                    confirmed=[]
                    report['internal_timing_conflicts']+=1
                if not confirmed:
                    # Recover independently corroborated rows, not concatenated text.
                    # Repeated phrases must match uniquely in both directions; any
                    # other overlapping candidate in the confirming view is a veto.
                    def matches(t,u):
                        return (text_agrees(t.text,u.text) and abs(t.start-u.start)<=.35
                                and abs(t.end-u.end)<=.35 and min(t.end,u.end)>max(t.start,u.start)
                                and _timing_agreement([t],[u]))
                    for t in x:
                        peers=[u for u in y if matches(t,u)]
                        if len(peers)!=1: continue
                        u=peers[0]
                        if not valid([u],hi-lo) or row_pcm_conflicts(audio,u,0.): continue
                        if sum(matches(v,u) for v in x)!=1: continue
                        if any(v is not u and min(t.end,v.end)>max(t.start,v.start) for v in y): continue
                        if any(v is not t and min(u.end,v.end)>max(u.start,v.start) for v in x): continue
                        confirmed.append(t)
                    report['partial_agreement_rows']+=len(confirmed)
                    if not valid(y,hi-lo):
                        report['weak_confirmation_salvaged_rows']+=len(confirmed)
                    partial_agreement=bool(confirmed)
            if confirmed:
                additions=audible_additions([shifted(s,lo,hi) for s in confirmed])
                if additions and not any(overlaps_existing(s) for s in additions):
                    output.extend(additions)
                    for s in additions: occupied.add(s.start,s.end)
                    report['recovered']+=len(additions)
                    if adaptive_gaps:
                        # Agreement about a sentence does not establish coverage of the entire hole.
                        # Ignore short VAD tails; inspect only substantial residuals, once, after original jobs.
                        residual=uncovered([(a,b)],additions,minimum=round(.8*RATE))
                        if partial_agreement:
                            # Explicitly disputed short speech is not just an unverified
                            # VAD tail. Preserve it for review without another auto retry.
                            for ra,rb in uncovered([(a,b)],additions,minimum=RATE//5):
                                if rb-ra>=round(.8*RATE): continue
                                if any(min(rb,round((lo+t.end)*RATE))>max(ra,round((lo+t.start)*RATE))
                                       for t in [*x,*y]):
                                    defer(ra/RATE,rb/RATE,'partial_agreement_conflict')
                                    if pending is not None: pending.append((ra/RATE,rb/RATE,[]))
                        is_followup=(kind,lo,hi,index) in followups
                        # Small speculative improvement cannot justify another
                        # Whisper round on a long remaining target. Preserve
                        # the residual for independent verification/review.
                        gained=(b-a)-sum(y-x for x,y in uncovered([(a,b)],additions,minimum=1))
                        material_gain=gained>=min(3200,max(1280,round((b-a)*.1)))
                        for ra,rb in residual:
                            child=('gap',ra/RATE,rb/RATE,None)
                            if material_gain and not is_followup and child not in followups and len(followups)<64:
                                followups.add(child); jobs.append(child)
                                report['partial_gap_followups']+=1
                            else:
                                report['partial_gap_remaining']+=1
                                if not material_gain:report['followup_no_material_gain']+=1
                                defer(ra/RATE,rb/RATE,'partial_coverage' if material_gain else 'no_material_gain')
                                if pending is not None: pending.append((ra/RATE,rb/RATE,[]))
                    continue
            candidates=[[shifted(s,lo,hi) for s in v] for v in (x,y or []) if valid(v,hi-lo)]
            defer(lo,hi,'inference_budget' if y is None else 'unconfirmed_candidate',original=' '.join(s.text for s in x))
            if pending is not None and (y is not None or adaptive_gaps): pending.append((lo,hi,candidates))
    if adaptive_gaps:
        # Measure coverage rather than infer transcript accuracy from call counts.
        remaining = uncovered(spans, output, minimum=1)
        before_samples = sum(b-a for a,b in all_holes)
        after_samples = sum(b-a for a,b in remaining)
        report['coverage_delta'] = dict(before_samples=before_samples,
            after_samples=after_samples, net_covered_samples=before_samples-after_samples,
            before_regions=len(all_holes), after_regions=len(remaining), sample_rate=RATE,
            scope='VAD coverage only; not verified transcript completeness')
    check()
    if progress: progress(progress_total,progress_total,'Hoàn tất kiểm chứng chọn lọc · giữ vùng chưa xác nhận')
    check()
    return sorted(output,key=lambda s:s.start),report
