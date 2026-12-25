"""Explicit user-reviewed recall pass, using real contiguous audio, not synthetic packs.
Existing cues and accepted proposals are protected; no fabricated word timing.
"""
import math
from .speech_first import check
from .adaptive_asr import suspicious
from .dialogue_recovery import _pcm
from .recovery_content_audit import select_rows, report_conflicts
from .asr_recovery import _shift, _norm
from .precision_asr import word_bounds
from .asr_word_evidence import valid_word_evidence


def residual_windows(regions, cues, minimum=200):
    from .interval_geometry import subtract
    from .dialogue_recovery import cue_coverage
    return subtract(((max(0,a),b) for a,b in regions), cue_coverage(cues), minimum)


def project_row(row, origin, a, b, length):
    """Project native timing; extract only complete confident words across edges."""
    if not isinstance(row.text,str) or not _norm(row.text) or suspicious(row): return None
    if not (math.isfinite(row.start) and math.isfinite(row.end) and 0<=row.start<row.end<=length): return None
    # Validate supplied word evidence even when the whole segment fits.
    # A malformed word list must not silently become trusted segment timing.
    words=getattr(row,'words',None) or []
    if not valid_word_evidence(row,length): return None
    lo,hi=word_bounds(row)
    if a<=round(origin+lo*1000)<round(origin+hi*1000)<=b:
        return _shift(row,start=lo+origin/1000,end=hi+origin/1000,words=[_shift(w,start=w.start+origin/1000,end=w.end+origin/1000) for w in words] if all(lo<=w.start<w.end<=hi for w in words) else [])
    if not words: return None
    chosen=[]
    for w in words:
        x,y,p=w.start,w.end,w.probability
        left,right=round(origin+x*1000),round(origin+y*1000)
        if right<=a or left>=b: continue
        # Do not split a word or silently omit a weak word inside the target.
        if not (a<=left<right<=b and p>=.60): return None
        chosen.append(w)
    if not chosen: return None
    text=''.join(w.word for w in chosen).strip()
    if not _norm(text): return None
    return _shift(row,start=chosen[0].start+origin/1000,end=chosen[-1].end+origin/1000,text=text,words=[_shift(w,start=w.start+origin/1000,end=w.end+origin/1000) for w in chosen])


def projection_candidates(row, origin, group, starts, ends):
    from bisect import bisect_right, bisect_left
    bounds=[(getattr(row,'start',None),getattr(row,'end',None))]
    bounds.extend((getattr(w,'start',None),getattr(w,'end',None)) for w in (getattr(row,'words',None) or []))
    if not all(isinstance(v,(int,float)) and math.isfinite(v) for pair in bounds for v in pair):
        return group
    left=round(origin+min(a for a,b in bounds)*1000)
    right=round(origin+max(b for a,b in bounds)*1000)
    if left>=right: return group
    return group[bisect_right(ends,left):bisect_left(starts,right)]


def cacheable_context_rows(rows, duration=None):
    """Do not let checkpoint serialization normalize malformed evidence."""
    def numeric(v):
        return isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v)
    for r in rows:
        if not valid_word_evidence(r,duration): return False
        if not all(numeric(getattr(r,k,None)) for k in ('start','end','avg_logprob','no_speech_prob','compression_ratio')): return False
        for w in getattr(r,'words',None) or []:
            if not isinstance(getattr(w,'word',None),str): return False
            if not all(numeric(getattr(w,k,None)) for k in ('start','end','probability')): return False
    return True


class DeepGapReview(list):
    def __init__(self,cues,report):
        super().__init__(cues)
        self.deep_report=report


def has_pcm_signal(stream, a, b, cancel=None):
    """Scan exact zero PCM in bounded blocks without allocating float audio."""
    from .recovery_evidence import evidence_for
    check(cancel)
    if not 0 <= a < b <= stream.getnframes():
        raise ValueError("Vùng PCM không hợp lệ")
    evidence = evidence_for(stream)
    if evidence is not None:
        cached = evidence.lookup(a, b)
        if cached is not None: return cached
    start = a
    stream.setpos(a)
    found=False
    while a<b:
        check(cancel)
        n=min(32768,b-a)
        data=stream.readframes(n)
        if len(data)!=2*n:raise ValueError('PCM bị cắt cụt.')
        if not found and data.count(0)!=len(data):found=True
        a+=n
    if evidence is not None:
        evidence.remember(start, b, found, 2*(b-start))
    return found


def recover_residual(model, stream, regions, proposals, language, opts, cancel=None, progress=None, *, checkpoint=None, mode=None, budget=None, priority_targets=(), preserve_target_boundaries=False):
    """Bounded extra decode on real contiguous PCM; project only into targets."""
    import numpy as np
    from time import perf_counter
    from .acoustic_intelligence import recovery_view
    from .asr_checkpoint import load_stage, save_stage
    from .recovery_policy import POLICIES, DecodeBudget, context_groups, rank_evidence_groups, needs_acoustic_ranking, affordable_prefix
    from .recovery_evidence import SpectralRecoveryEvidence
    if not hasattr(stream,'_vnvoice_spectral_evidence'):
        stream._vnvoice_spectral_evidence=SpectralRecoveryEvidence()
    spectral=stream._vnvoice_spectral_evidence
    spectral_before=spectral.report()
    policy=POLICIES[mode or 'deep']
    if budget is None: budget=DecodeBudget(policy.calls,policy.seconds)
    result=list(proposals); end=stream.getnframes()//16
    # Clip targets to real PCM before planning, never decode outside the source.
    regions=[(max(0,a),min(end,b)) for a,b in regions if min(end,b)>max(0,a)]
    targets=[r for target in regions for r in residual_windows([target],proposals,minimum=100)] if preserve_target_boundaries else residual_windows(regions,proposals,minimum=100)
    # Keep individual targets within the real-context decoder limit too.
    # Balance chunks so the last one is not an unusably short remainder.
    from .recovery_policy import split_at_quiet_boundaries
    targets=split_at_quiet_boundaries(targets,stream,cancel)
    report=dict(planned=len(targets),checked=0,reused=0,silent=0,deferred=0, target_ms=sum(b-a for a,b in targets))
    # Use an exact (1 ms) coverage ledger separately from actionable gaps.
    # A tail shorter than 100 ms is not automatically recovered speech.
    def uncovered_ms():
        return sum(b-a for a,b in residual_windows(targets,result,minimum=1))
    report['initial_uncovered_ms']=uncovered_ms()
    from collections import defaultdict
    from .recovery_region_state import summarize_residual, plan_residual
    observations=defaultdict(list)
    context_attempted=[]
    def note(reason, group):
        observations[reason].extend(group)
    # Aggregate task-local strategy outcomes, not confidence or speech labels.
    # Measure only the current group's coverage so unrelated cues cannot
    # inflate a route's contribution. No decoded rows are retained here.
    report['strategy_outcomes']={}
    from .recovery_strategy_memory import StrategyDirector
    strategy_memory=StrategyDirector()
    from .verified_strategy_memory import load as load_verified, valid_scope, digest, cue_key
    verified=load_verified(checkpoint) if mode=='deep' else []
    report['verified_strategy_history']=len(verified)
    report['verified_strategy_candidates']=[]
    if mode=='deep' and valid_scope(checkpoint):
        from pathlib import Path
        report['verified_strategy_scope']=Path(checkpoint).name
    # Reviewed observations are advisory, never evidence of silence.
    for entry in verified:
        strategy_memory.observe(entry['id'],entry['route'],entry['target'],entry['gain'],reviewed=True)
    primary_routes={}
    known_routes={'dc_corrected_gain','coherent_tone_reduction','stationary_noise_local_gain','stationary_noise_reduction','original_gain','speech_band_local_gain','speech_band','raw_fallback'}
    report['cached_primary_route_hits']=0
    report['legacy_primary_route_restored']=0
    report['adaptive_raw_reorders']=0
    report['adaptive_raw_memory_incomparable']=0
    report['adaptive_raw_history_reorders']=0
    report['adaptive_raw_replay_reorders']=0
    report['adaptive_raw_cost_reorders']=0
    report['adaptive_raw_cost_priority_ms']=0
    from .recovery_efficiency import RecoveryEfficiency
    efficiency=RecoveryEfficiency()
    report['adaptive_raw_efficiency_reorders']=0
    def observe_strategy(route, group, marker, elapsed=0.0, decoded=False):
        # Groups are disjoint residual targets at dispatch. Only examine
        # newly appended proposals; avoid repeatedly scanning the full transcript.
        before=sum(b-a for a,b in group)
        after=sum(b-a for a,b in residual_windows(group,result[marker:],minimum=1))
        outcome=report['strategy_outcomes'].setdefault(route,dict(groups=0,decode_calls=0,coverage_gain_ms=0,no_gain_groups=0,elapsed_seconds=0.0))
        gain=max(0,before-after)
        note('decode_observed' if decoded else 'cache_observed',group)
        outcome['groups']+=1
        outcome['decode_calls']+=int(decoded)
        outcome['coverage_gain_ms']+=gain
        outcome['no_gain_groups']+=int(gain==0)
        outcome['elapsed_seconds']+=max(0.0,elapsed)
        return gain
    conflicts=set()
    from .recovery_candidate_gate import signal_cues
    def timed_rows(rows,a,b):
        return signal_cues(stream,select_rows(rows,a,b,conflicts),cancel,report)
    pending=[]; started=perf_counter(); done=0
    def key(a,b): return f'gap-deep-{mode+"-" if mode else ""}{a}-{b}'
    def update():
        if progress:
            if mode=='deep': progress(round(85*min(done,len(targets))/max(1,len(targets))),100,'Phục hồi chọn lọc · kiểm tra phần còn thiếu')
            else: progress(min(done,len(targets)),max(1,len(targets)),'Phục hồi chọn lọc · kiểm tra phần còn thiếu')
    for a,b in targets:
        check(cancel)
        stage=key(a,b)
        cached=load_stage(checkpoint,stage,end/1000) if mode is None else None
        if cached is not None and cached[1]==language and all(a<=round(r.start*1000)<round(r.end*1000)<=b and isinstance(r.text,str) and r.text.strip() for r in cached[0]):
            marker=len(result)
            report['reused']+=1; result.extend(timed_rows(cached[0],a,b)); done+=1; update()
            observe_strategy('legacy_cache',[(a,b)],marker); continue
        if not has_pcm_signal(stream,a*16,b*16,cancel):
            note('pcm_zero',[(a,b)]); report['silent']+=1; done+=1; update(); continue
        pending.append((a,b))
    groups=list(context_groups(pending,end,policy.group_gap_ms if mode else 0))
    # A large context group may not fit even though individual targets do.
    # Keep full groups whenever affordable; fall back to smaller real-context
    # groups without spending budget on rejected plans.
    from .recovery_policy import PaddingEvidence, fit_silent_padding
    primary_padding = PaddingEvidence(stream)
    def full_affordable(lo,hi,group):
        return budget.can_claim((hi-lo)/1000) or any(
            budget.can_claim((y-x)/1000)
            for x,y,_ in context_groups(group,end,0))
    def padding_affordable(group):
        # A grouped window can be unaffordable even when one of its members
        # fits after removing only exact-zero outer padding. Do not classify
        # this as a failed attempt or grant any additional decode budget.
        if mode not in ('balanced','deep') or not budget.can_claim(.001):
            return False
        for x,y,one in context_groups(group,end,0):
            check(cancel)
            if fit_silent_padding(stream,x,y,one[0],budget,cancel,primary_padding) is not None:
                return True
        return False
    def affordable(lo,hi,group):
        return full_affordable(lo,hi,group) or padding_affordable(group)
    report['budget_split_groups']=0
    report['padding_salvage_groups']=0
    report['silent_padding_admissions']=0
    report['silent_padding_saved_ms']=0
    report['context_cache_hits']=0
    report['empty_context_hits']=0
    report['routes']={}
    report['single_context_hits']=0
    report['single_context_saved_ms']=0
    # RC659: a second, raw view is optional in explicit deep mode only.
    # Primary contexts always get first claim on the shared budget.
    report.update(raw_retry_calls=0,raw_retry_hits=0,raw_retry_recovered=0,raw_retry_deferred=0,raw_retry_equivalent=0,raw_retry_partial=0,raw_retry_resolved_before_decode=0,raw_retry_silent=0,raw_retry_silent_ms=0,raw_cache_fallback_hits=0,raw_cache_fallback_recovered=0,raw_distinct_checks_avoided=0,raw_short_cache_hits=0,raw_short_cache_gain_ms=0)
    raw_pending=[]
    from importlib.metadata import version, PackageNotFoundError
    try: runtime=version('ctranslate2')
    except PackageNotFoundError: runtime='unknown'
    def context_key(lo,hi):
        # The parent checkpoint is bound to PCM and model. Include the actual
        # context and decoder contract, not merely the projected target.
        from hashlib import sha256
        import json
        payload=['rc657-context-v1',lo,hi,language,mode,opts,runtime]
        return 'gap-context-'+sha256(json.dumps(payload,sort_keys=True).encode()).hexdigest()
    def cached_context(lo,hi):
        stage=context_key(lo,hi) if mode is not None and checkpoint is not None else None
        cached=load_stage(checkpoint,stage,(hi-lo)/1000,include_route=True) if stage else None
        if cached is not None and (cached[1]!=language or not cacheable_context_rows(cached[0],(hi-lo)/1000)): cached=None
        return stage,cached
    report['grouped_trimmed_replay_hits']=0
    report['grouped_raw_evidence_hits']=0
    report['grouped_partial_evidence_hits']=0
    report['grouped_partial_evidence_gain_ms']=0
    report['grouped_partial_conflicts']=0
    report['grouped_partial_trimmed_hits']=0
    report['singleton_partial_trimmed_hits']=0
    report['singleton_partial_trimmed_gain_ms']=0
    report['residual_execution_replans']=0
    report['residual_execution_cached_gain_ms']=0
    report['trimmed_context_replay_hits']=0
    report['trimmed_context_replay_ms']=0
    def trimmed_pointer(lo,hi,partial=False):
        return checkpoint/(context_key(lo,hi)+('-trimmed-partial-v1.json' if partial else '-trimmed-v1.json'))
    def complete_projection(cached,lo,hi,target):
        a,b=target
        projected=[]
        for row in cached[0]:
            check(cancel)
            candidate=project_row(row,lo,a,b,(hi-lo)/1000)
            if candidate is not None: projected.append(candidate)
        return not residual_windows([target],timed_rows(projected,a,b),minimum=1)
    def read_trimmed(lo,hi,partial=False):
        import json
        path=trimmed_pointer(lo,hi,partial)
        if path.stat().st_size>256: return []
        value=json.loads(path.read_text(encoding='utf-8'))
        if isinstance(value,list) and len(value)==2 and all(type(v) is int for v in value):
            value=[value]
        if not isinstance(value,list) or len(value)>8: return []
        return [(v[0],v[1]) for v in value if isinstance(v,list) and len(v)==2 and all(type(n) is int for n in v)]
    def trimmed_candidates(lo,hi,group,partial=False):
        if checkpoint is None or mode not in ('balanced','deep') or len(group)!=1: return
        try:
            a,b=group[0]
            for x,y in read_trimmed(lo,hi,partial):
                check(cancel)
                if not lo<=x<=a<b<=y<=hi or (x,y)==(lo,hi): continue
                if x-lo>max(0,a-lo-300) or hi-y>max(0,hi-b-300): continue
                _,cached=cached_context(x,y)
                if cached is None: continue
                if (x>lo and has_pcm_signal(stream,lo*16,x*16,cancel)) or (y<hi and has_pcm_signal(stream,y*16,hi*16,cancel)): continue
                yield x,y,cached
        except InterruptedError: raise
        except (OSError,ValueError,TypeError,OverflowError,RecursionError): return
    def trimmed_replay(lo,hi,group):
        for x,y,cached in trimmed_candidates(lo,hi,group):
            if complete_projection(cached,x,y,group[0]): return x,y,cached
    def remember_trimmed(original,lo,hi,group):
        if checkpoint is None or original==(lo,hi) or len(group)!=1: return
        _,cached=cached_context(lo,hi)
        if cached is None: return
        a,b=group[0]
        projected=[]
        for row in cached[0]:
            check(cancel)
            candidate=project_row(row,lo,a,b,(hi-lo)/1000)
            if candidate is not None: projected.append(candidate)
        accepted=timed_rows(projected,a,b)
        if not accepted: return
        partial=bool(residual_windows(group,accepted,minimum=1))
        from .autonomous import atomic_json
        try: previous=read_trimmed(*original,partial=partial)
        except (OSError,ValueError,TypeError,OverflowError,RecursionError): previous=[]
        entries=[(lo,hi)]+[v for v in previous if v!=(lo,hi)]
        try: atomic_json(trimmed_pointer(*original,partial=partial),[lo,hi] if len(entries)==1 else entries[:8])
        except OSError: pass
    def project_group(rows,lo,hi,group,reused,raw_views=None):
        nonlocal done
        duration=(hi-lo)/1000
        # Materialize the generator once; a raised/cancelled decoder never
        # emits proof. Cache projections alone do not prove full contexts.
        if mode=='balanced':
            if not isinstance(rows,(list,tuple)):
                materialized=[]
                for row in rows:
                    check(cancel); materialized.append(row)
                rows=materialized
            from .recovery_attempt_evidence import valid_native_rows
            if valid_native_rows(rows,duration):context_attempted.extend(group)
        projected={r:[] for r in group}
        target_starts=[a for a,b in group]
        target_ends=[b for a,b in group]
        for row in rows:
            check(cancel)
            for a,b in projection_candidates(row,lo,group,target_starts,target_ends):
                r=project_row(row,lo,a,b,duration)
                if r is not None: projected[a,b].append(r)
        check(cancel)
        accepted_by_target={}
        for a,b in group:
            report['reused' if reused else 'checked']+=1
            if mode is None: save_stage(checkpoint,key(a,b),projected[a,b],language,end/1000)
            accepted=timed_rows(projected[a,b],a,b)
            result.extend(accepted)
            if mode=='deep': accepted_by_target[a,b]=accepted
        if mode=='deep':
            # A valid first phrase is not evidence that the entire target is covered.
            # Retry substantial residuals only; keep the first accepted phrase.
            unresolved=[]; short_cached=[]
            for a,b in group:
                accepted=accepted_by_target[a,b]
                if not accepted:
                    unresolved.append((a,b))
                else:
                    tails=residual_windows([(a,b)],accepted,minimum=200)
                    # Short residuals cannot justify a fresh decode, but an
                    # already completed raw context may contain valid words.
                    if checkpoint is not None:
                        short=[(x,y) for x,y in residual_windows([(a,b)],accepted,minimum=100) if y-x<200]
                        short_cached.extend(short)
                    report['raw_retry_partial']+=len(tails)
                    unresolved.extend(tails)
            if short_cached: raw_pending.append((lo,hi,short_cached,None,'short'))
            if unresolved:
                distinct=None
                if raw_views is not None and raw_views[0] is raw_views[1]:
                    distinct=False
                elif raw_views is not None and not budget.can_claim((unresolved[-1][1]-unresolved[0][0])/1000):
                    # Even the unpadded target span cannot fit the remaining budget.
                    # Cached raw evidence is still checked in the final phase.
                    report['raw_distinct_checks_avoided']+=1
                elif raw_views is not None:
                    from .recovery_strategy import materially_distinct_view
                    distinct=materially_distinct_view(*raw_views)
                raw_pending.append((lo,hi,unresolved,distinct,False))
        done+=len(group); update()
    def use_cached(cached,lo,hi,group):
        if cached[2] in known_routes:
            primary_routes[lo,hi]=cached[2]
            report['cached_primary_route_hits']+=1
        report['context_cache_hits']+=1
        report['empty_context_hits']+=int(not cached[0])
        marker=len(result)
        project_group(cached[0],lo,hi,group,True)
        observe_strategy('primary_cache',group,marker)
    # Reuse completed contexts before acoustic ranking: cached work is free
    # and must not distort the priority or budget of remaining new work.
    def singleton_trimmed_rows(lo,hi,group,existing=()):
        from .video_tools import Cue
        a,b=group[0]
        accepted=[]
        for x,y,prior in trimmed_candidates(lo,hi,group,partial=True):
            for row in prior[0]:
                check(cancel)
                candidate=project_row(row,x,a,b,(y-x)/1000)
                if candidate is None: continue
                cue=Cue(round(candidate.start*1000),round(candidate.end*1000),candidate.text.strip())
                if not signal_cues(stream,[cue],cancel,report):continue
                if any(c.start_ms<cue.end_ms and cue.start_ms<c.end_ms for c in (*existing,*accepted)): continue
                accepted.append(cue)
        return accepted
    fresh=[]
    for lo,hi,group in groups:
        check(cancel)
        _,cached=cached_context(lo,hi)
        if cached is not None:
            marker=len(result)
            use_cached(cached,lo,hi,group)
            if len(group)==1 and residual_windows(group,result[marker:],minimum=1):
                extra=singleton_trimmed_rows(lo,hi,group,result[marker:])
                if extra:
                    before=sum(b-a for a,b in residual_windows(group,result[marker:],minimum=1))
                    result.extend(extra)
                    report['singleton_partial_trimmed_hits']+=1
                    report['singleton_partial_trimmed_gain_ms']+=before-sum(b-a for a,b in residual_windows(group,result[marker:],minimum=1))
        elif (replay:=trimmed_replay(lo,hi,group)) is not None:
            x,y,cached=replay
            report['trimmed_context_replay_hits']+=1
            report['trimmed_context_replay_ms']+=y-x
            use_cached(cached,x,y,group)
        elif mode is None or checkpoint is None: fresh.append((lo,hi,group))
        elif len(group)==1:
            if budget.can_claim(0.001):
                fresh.append((lo,hi,group)); continue
            # Recover partial trimmed evidence even when grouping did not change.
            # When new decode is possible, preserve its full-context priority.
            # Only use partial evidence here when no budget remains.
            a,b=group[0]
            accepted=singleton_trimmed_rows(lo,hi,group)
            if not accepted:
                fresh.append((lo,hi,group))
                continue
            marker=len(result)
            result.extend(accepted)
            remaining=residual_windows(group,accepted,minimum=100)
            report['singleton_partial_trimmed_hits']+=1
            report['singleton_partial_trimmed_gain_ms']+=b-a-sum(v-u for u,v in residual_windows(group,accepted,minimum=1))
            observe_strategy('singleton_partial_cache',group,marker)
            if remaining:
                if mode=='deep': raw_pending.append((lo,hi,remaining,None,True))
                note('primary_budget_deferred',remaining); report['deferred']+=1; done+=1; update()
            else:
                report['reused']+=1; done+=1; update()
        else:
            # An exact single-target context is still valid when the new plan
            # merges it with neighbours. Only reuse successful projections;
            # empty single contexts do not rule out better grouped evidence.
            unresolved=[]
            for x,y,one in context_groups(group,end,0):
                _,single=cached_context(x,y)
                a,b=one[0]
                # Reuse complete singleton evidence even when grouping changed.
                # Preserve the old projection rule for exact primary caches.
                replay=trimmed_replay(x,y,one) if single is None else None
                if replay is not None:
                    rx,ry,rcached=replay
                    report['grouped_trimmed_replay_hits']+=1
                    report['trimmed_context_replay_hits']+=1
                    report['trimmed_context_replay_ms']+=ry-rx
                    use_cached(rcached,rx,ry,one)
                    continue
                raw=None
                if mode=='deep':
                    raw=load_stage(checkpoint,context_key(x,y)+'-raw-v1',(y-x)/1000)
                    if raw is not None and raw[1]==language and cacheable_context_rows(raw[0],(y-x)/1000) and complete_projection(raw,x,y,(a,b)):
                        marker=len(result)
                        project_group(raw[0],x,y,one,True)
                        report['grouped_raw_evidence_hits']+=1
                        observe_strategy('raw_cache',one,marker)
                        continue
                projected=[]
                if single is not None:
                    for r in single[0]:
                        check(cancel)
                        candidate=project_row(r,x,a,b,(y-x)/1000)
                        if candidate is not None: projected.append(candidate)
                # Do not skip a larger contextual decode when the old single
                # attempt still leaves a recoverable gap (>=100 ms).
                covered=timed_rows(projected,a,b)
                if covered and not residual_windows(one,covered,minimum=100):
                    report['context_cache_hits']+=1
                    report['reused']+=1
                    report['single_context_hits']+=1
                    report['single_context_saved_ms']+=b-a
                    marker=len(result)
                    result.extend(covered)
                    observe_strategy('singleton_cache',one,marker)
                    done+=1; update()
                else:
                    # Retain non-overlapping native rows from both exact singleton
                    # views. Never truncate a conflicting segment to manufacture
                    # new timing; primary evidence has precedence.
                    from .video_tools import Cue
                    accepted=[]
                    sources=[(x,y,single[0],False)] if single is not None else []
                    if raw is not None and raw[1]==language and cacheable_context_rows(raw[0],(y-x)/1000):
                        sources.append((x,y,raw[0],False))
                    for tx,ty,tcached in trimmed_candidates(x,y,one,partial=True):
                        sources.append((tx,ty,tcached[0],True))
                    for sx,sy,rows,is_trimmed in sources:
                        before_count=len(accepted)
                        for r in rows:
                            check(cancel)
                            candidate=project_row(r,sx,a,b,(sy-sx)/1000)
                            if candidate is None: continue
                            cue=Cue(round(candidate.start*1000),round(candidate.end*1000),candidate.text.strip())
                            if not signal_cues(stream,[cue],cancel,report):continue
                            overlaps=[c for c in accepted if c.start_ms<cue.end_ms and cue.start_ms<c.end_ms]
                            if overlaps:
                                if cue not in overlaps: report['grouped_partial_conflicts']+=1
                                continue
                            accepted.append(cue)
                        if is_trimmed and len(accepted)>before_count: report['grouped_partial_trimmed_hits']+=1
                    if accepted:
                        marker=len(result)
                        result.extend(accepted)
                        remaining=residual_windows(one,accepted,minimum=100)
                        report['grouped_partial_evidence_hits']+=1
                        report['grouped_partial_evidence_gain_ms']+=b-a-sum(v-u for u,v in residual_windows(one,accepted,minimum=1))
                        observe_strategy('singleton_partial_cache',one,marker)
                        if not remaining:
                            report['reused']+=1; done+=1; update()
                        unresolved.extend(remaining)
                    else: unresolved.extend(one)
            reduced=list(context_groups(unresolved,end,policy.group_gap_ms if mode else 0))
            # Shrinking a group can recreate a known incomplete singleton.
            # Preserve the new, wider context when that would prevent a new
            # attempt, while projecting only the unresolved target intervals.
            if unresolved!=group and any(cached_context(x,y)[1] is not None for x,y,_ in reduced):
                fresh.append((lo,hi,unresolved))
            else:
                fresh.extend(reduced)
    # RC718: deep mode also needs evidence-driven selection when its
    # larger budget is exhausted. Never rank work that cannot fit even as
    # a singleton; keep it in the queue so deferral remains explicit.
    ranked = False
    if mode in ('balanced', 'deep') and needs_acoustic_ranking(fresh,budget):
        eligible=[]; deferred=[]
        for lo,hi,g in fresh:
            check(cancel)
            (eligible if affordable(lo,hi,g) else deferred).append((lo,hi,g))
        if len(eligible)>1 and needs_acoustic_ranking(eligible,budget):
            fresh=rank_evidence_groups(eligible,stream,cancel)+deferred
            ranked=True
    report['acoustic_ranked']=ranked
    # When returning to a deferred real-context stage, prioritize its exact
    # remaining target rather than letting fresh acoustic rank starve it.
    # Never grant extra budget or classify another group as silence.
    from .recovery_attempt_evidence import windows,within
    from .interval_geometry import OccupiedIndex
    priority=windows(priority_targets)
    report['context_resume_priority_groups']=0
    if mode=='balanced' and priority and within(priority,regions):
        idx=OccupiedIndex(priority)
        def has_priority(item):
            check(cancel)
            return any(idx.overlaps(a,b) for a,b in item[2])
        head=[]; tail=[]
        for item in fresh:
            (head if has_priority(item) else tail).append(item)
        report['context_resume_priority_groups']=len(head)
        fresh=head+tail
    from collections import deque
    queue=deque(fresh)
    while queue:
        lo,hi,group=queue.popleft()
        check(cancel)
        original=(lo,hi)
        duration=(hi-lo)/1000
        stage,cached=cached_context(lo,hi)
        if cached is None and len(group)>1 and not budget.can_claim(duration):
            pieces = []
            if full_affordable(lo,hi,group):
                # Preserve the original longest affordable prefix policy.
                cut=affordable_prefix(group,end,policy.group_gap_ms if mode else 0,budget,cancel)
                pieces=list(context_groups(group[:cut],end,policy.group_gap_ms if mode else 0))
                pieces+=list(context_groups(group[cut:],end,policy.group_gap_ms if mode else 0))
            elif padding_affordable(group):
                # None of the full singleton contexts fits. Split into actual
                # singleton windows; execution rechecks the current budget
                # and only trims verified silent padding. Keep every target.
                pieces=list(context_groups(group,end,0))
                report['padding_salvage_groups']+=1
            if pieces:
                queue.extendleft(reversed(pieces))
                report['budget_split_groups']+=1
                continue
        # Only rescue an otherwise deferred singleton. Preserve the original
        # cache check and all speech-bearing context; the new context has its
        # own exact decoder identity and native timing origin.
        if cached is None and mode in ('balanced','deep') and len(group)==1 and not budget.can_claim(duration):
            fitted=fit_silent_padding(stream,lo,hi,group[0],budget,cancel,primary_padding)
            if fitted is not None:
                old_ms=hi-lo
                lo,hi=fitted
                duration=(hi-lo)/1000
                stage,cached=cached_context(lo,hi)
                report['silent_padding_admissions']+=1
                report['silent_padding_saved_ms']+=old_ms-(hi-lo)
        if cached is None and not budget.claim(duration):
            # RC934: a positive but insufficient budget is not a reason to
            # discard valid partial evidence. Replan only after full-context
            # admission failed, so a complete new sentence retains precedence.
            if mode in ('balanced','deep') and len(group)==1:
                accepted=singleton_trimmed_rows(*original,group)
                if accepted:
                    marker=len(result)
                    result.extend(accepted)
                    gain=observe_strategy('singleton_partial_cache',group,marker)
                    report['singleton_partial_trimmed_hits']+=1
                    report['singleton_partial_trimmed_gain_ms']+=gain
                    report['residual_execution_cached_gain_ms']+=gain
                    remaining=residual_windows(group,accepted,minimum=100)
                    if mode=='deep' and checkpoint is not None and remaining:
                        raw_pending.append((*original,remaining,None,True))
                    # Strictly smaller targets ensure termination. Retain the
                    # same global budget and exact native projection bounds.
                    if remaining and gain>0:
                        pieces=list(context_groups(remaining,end,policy.group_gap_ms))
                        queue.extendleft(reversed(pieces))
                        report['residual_execution_replans']+=1
                        continue
                    report['reused']+=1; done+=1; update(); continue
            # A completed raw stage is independent evidence. If primary
            # admission fails, still project that evidence in the final phase,
            # without granting a new decode or displacing primary work.
            if mode=='deep' and checkpoint is not None:
                raw_pending.append((lo,hi,group,None,True))
            note('primary_budget_deferred',group); report['deferred']+=len(group); done+=len(group); update(); continue
        if cached is not None:
            remember_trimmed(original,lo,hi,group)
            use_cached(cached,lo,hi,group)
            continue
        else:
            marker=len(result); route_started=perf_counter()
            audio=_pcm(stream,lo*16,hi*16)
            view,route=recovery_view(audio)
            if route=='unusable' or view.shape!=audio.shape or not np.isfinite(view).all() or not np.any(view):
                view=audio; route='raw_fallback'
            report['routes'][route]=report['routes'].get(route,0)+1
            beam=min(6,max(3,opts['beam_size'])) if mode=='balanced' else min(10,max(6,opts['beam_size']+2))
            rows,_=model.transcribe(view,language=None if language=='auto' else language,
                beam_size=beam,patience=opts['patience'] if mode=='balanced' else max(1.3,opts['patience']),
                vad_filter=False,word_timestamps=True,temperature=0.,condition_on_previous_text=False,
                no_speech_threshold=.8,hallucination_silence_threshold=None)
            # Fully consume before storing; cancellation/failure never writes
            # an empty result masquerading as a completed inference.
            if stage:
                materialized=[]
                for row in rows:
                    check(cancel); materialized.append(row)
                check(cancel)
                if cacheable_context_rows(materialized,duration):
                    save_stage(checkpoint,stage,materialized,language,duration,route=route)
                rows=materialized
        memo_hit=getattr(model,'_vnvoice_last_cache_hit',False) is True
        project_group(rows,lo,hi,group,memo_hit,(audio,view) if mode=='deep' else None)
        remember_trimmed(original,lo,hi,group)
        primary_routes[lo,hi]=route
        observe_strategy('primary:'+route,group,marker,perf_counter()-route_started,not memo_hit)
        if original==(lo,hi) and len(group)==1 and residual_windows(group,result[marker:],minimum=1):
            extra=singleton_trimmed_rows(lo,hi,group,result[marker:])
            if extra:
                before=sum(b-a for a,b in residual_windows(group,result[marker:],minimum=1))
                result.extend(extra)
                report['singleton_partial_trimmed_hits']+=1
                report['singleton_partial_trimmed_gain_ms']+=before-sum(b-a for a,b in residual_windows(group,result[marker:],minimum=1))
    # A filtered view can suppress useful phonetic evidence. Retry wholly
    # unresolved targets and substantial partial gaps, using the *same* real context
    # with original PCM. Never replace or overlap a successful primary cue.
    # Separate namespace preserves old enhanced caches and remembers raw misses.
    report['primary_remaining_ms']=sum(b-a for a,b in residual_windows(regions,result,minimum=100))
    report['primary_uncovered_ms']=uncovered_ms()
    report['primary_coverage_gain_ms']=report['initial_uncovered_ms']-report['primary_uncovered_ms']
    report['raw_identical_primary_skips']=0
    report['raw_identical_primary_context_ms']=0
    report['raw_ranked']=False
    report['raw_ranked_groups']=0
    report['raw_short_after_cache']=0
    report['raw_cache_first_ms']=0
    report['raw_padding_admissions']=0
    report['raw_padding_saved_ms']=0
    report['raw_padding_cache_hits']=0
    report['raw_trimmed_pcm_bytes_avoided']=0
    report['raw_trimmed_replay_hits']=0
    report['raw_trimmed_replay_gain_ms']=0
    report['raw_grouped_trimmed_replay_gain_ms']=0
    report['raw_actual_cost_estimates']=0
    report['raw_actual_cost_trimmed']=0
    report['raw_padding_evidence_hits']=0
    report['raw_padding_evidence_reads']=0
    if mode=='deep':
        from .recovery_strategy import materially_distinct_view
        from .recovery_coverage_index import RecoveryCoverageIndex
        coverage=RecoveryCoverageIndex(result)
        retry_seconds=0.
        from .recovery_policy import PaddingEvidence
        padding_evidence=PaddingEvidence(stream)
        def fit_raw(lo,hi,group):
            from .recovery_policy import DecodeBudget, fit_silent_padding
            remaining=min(30-retry_seconds,budget.audio_limit-budget.seconds)
            allowance=DecodeBudget(min(4-report['raw_retry_calls'],budget.call_limit-budget.calls),max(0.,remaining))
            fitted=fit_silent_padding(stream,lo,hi,(group[0][0],group[-1][1]),allowance,cancel,padding_evidence)
            report['raw_padding_evidence_hits']=padding_evidence.hits
            report['raw_padding_evidence_reads']=padding_evidence.reads
            return fitted

        def raw_pointer(lo,hi):
            return checkpoint/(context_key(lo,hi)+'-raw-trimmed-v1.json')

        def raw_links(lo,hi):
            import json
            if checkpoint is None: return []
            try:
                path=raw_pointer(lo,hi)
                if path.stat().st_size>256: return []
                values=json.loads(path.read_text(encoding='utf-8'))
                if not isinstance(values,list) or len(values)>8: return []
                return [tuple(v) for v in values if isinstance(v,list) and len(v)==2 and all(type(n) is int for n in v)]
            except (OSError,ValueError,TypeError,RecursionError): return []

        def remember_raw(original,lo,hi):
            if checkpoint is None or original==(lo,hi): return
            from .autonomous import atomic_json
            entries=[(lo,hi)]+[v for v in raw_links(*original) if v!=(lo,hi)]
            try: atomic_json(raw_pointer(*original),entries[:8])
            except OSError: pass

        def raw_replays(lo,hi,group):
            for x,y in raw_links(lo,hi):
                check(cancel)
                a,b=group[0][0],group[-1][1]
                if not lo<=x<=a<b<=y<=hi or (x,y)==(lo,hi): continue
                if x-lo>max(0,a-lo-300) or hi-y>max(0,hi-b-300): continue
                if (x>lo and has_pcm_signal(stream,lo*16,x*16,cancel)) or (y<hi and has_pcm_signal(stream,y*16,hi*16,cancel)): continue
                cached=load_stage(checkpoint,context_key(x,y)+'-raw-v1',(y-x)/1000)
                if cached is not None and cached[1]==language and cacheable_context_rows(cached[0],(y-x)/1000):
                    yield x,y,cached

        def project_raw(rows,lo,hi,group,cache_only):
            duration=(hi-lo)/1000
            # Recompute residual targets against current result, rather than
            # trusting scheduling state. Exact same validator as primary pass.
            group=coverage.residual(group,minimum=100)
            starts=[a for a,b in group]; ends=[b for a,b in group]
            projected={r:[] for r in group}
            for row in rows:
                check(cancel)
                for a,b in projection_candidates(row,lo,group,starts,ends):
                    candidate=project_row(row,lo,a,b,duration)
                    if candidate is not None: projected[a,b].append(candidate)
            for a,b in group:
                accepted=timed_rows(projected[a,b],a,b)
                if accepted:
                    report['raw_retry_recovered']+=1; result.extend(accepted)
                    coverage.add(accepted)
                    if cache_only: report['raw_cache_fallback_recovered']+=1
        def live_group(group):
            current=coverage.residual(group,minimum=100)
            if not current:
                report['raw_retry_resolved_before_decode']+=len(group)
            live=[]
            for a,b in current:
                if has_pcm_signal(stream,a*16,b*16,cancel): live.append((a,b))
                else:
                    note('pcm_zero',[(a,b)])
                    report['raw_retry_silent']+=1
                    report['raw_retry_silent_ms']+=b-a
            return live
        # Project all completed raw evidence before spending any new budget.
        # Keep only scalar planning records, not PCM or decoded rows.
        fresh_raw=[]
        for lo,hi,group,distinct,cache_only in raw_pending:
            check(cancel)
            group=live_group(group)
            if not group: continue
            duration=(hi-lo)/1000
            stage=context_key(lo,hi)+'-raw-v1' if checkpoint is not None else None
            cached=load_stage(checkpoint,stage,duration) if stage else None
            if cached is not None and (cached[1]!=language or not cacheable_context_rows(cached[0],duration)): cached=None
            if cached is not None:
                marker=len(result)
                before=sum(b-a for a,b in coverage.residual(group,minimum=1))
                report['raw_retry_hits']+=1
                if cache_only is True: report['raw_cache_fallback_hits']+=1
                project_raw(cached[0],lo,hi,group,cache_only is True)
                after=sum(b-a for a,b in coverage.residual(group,minimum=1))
                gain=max(0,before-after)
                report['raw_cache_first_ms']+=gain
                observe_strategy('raw_cache',group,marker)
                # Reprojected, validated cache evidence includes zero-gain outcomes.
                # Keep it separate from fresh attempts and positive-only reviews.
                route=primary_routes.get((lo,hi))
                if route in known_routes and not cache_only and before>0:
                    strategy_memory.observe(digest([context_key(lo,hi),group,route]),route,before,gain,replayed=True)
                if cache_only=='short':
                    report['raw_short_cache_hits']+=1
                    report['raw_short_cache_gain_ms']+=gain
            for x,y,replay in raw_replays(lo,hi,group):
                current=coverage.residual(group,minimum=100)
                if not current: break
                marker=len(result)
                project_raw(replay[0],x,y,current,True)
                gain=observe_strategy('raw_cache',current,marker)
                report['raw_trimmed_replay_hits']+=1
                report['raw_trimmed_replay_gain_ms']+=gain
                report['raw_cache_first_ms']+=gain
            # Reuse independently completed singleton raw contexts when the
            # current plan joins targets. Validate against their original
            # context, and project only the remaining target, never its padding.
            for sx,sy,one in context_groups(group,end,0):
                if (sx,sy)==(lo,hi): continue
                for x,y,replay in raw_replays(sx,sy,one):
                    current=coverage.residual(one,minimum=100)
                    if not current: break
                    marker=len(result)
                    project_raw(replay[0],x,y,current,True)
                    gain=observe_strategy('raw_cache',current,marker)
                    report['raw_trimmed_replay_hits']+=1
                    report['raw_trimmed_replay_gain_ms']+=gain
                    report['raw_grouped_trimmed_replay_gain_ms']+=gain
                    report['raw_cache_first_ms']+=gain
            if cached is None and not cache_only and coverage.residual(group,minimum=100):
                fresh_raw.append((lo,hi,group,distinct,stage))
        # Acoustic ranking is advisory and only needed when retries compete.
        # Already equivalent views and unaffordable groups do not get profiled.
        candidates=[]
        for lo,hi,group,distinct,stage in fresh_raw:
            check(cancel)
            current=coverage.residual(group,minimum=100)
            if current!=group: group=live_group(group)
            note('raw_below_minimum',[(a,b) for a,b in group if b-a<200])
            report['raw_short_after_cache']+=sum(1 for a,b in group if b-a<200)
            group=[(a,b) for a,b in group if b-a>=200]
            if not group: continue
            # A completed primary raw fallback already used the identical PCM
            # and deep decoder options. Preserve cached raw evidence above,
            # but never spend another call on the same input/contract.
            if primary_routes.get((lo,hi))=='raw_fallback':
                report['raw_identical_primary_skips']+=1
                report['raw_identical_primary_context_ms']+=hi-lo
                note('raw_equivalent',group); report['raw_retry_equivalent']+=len(group); continue
            if distinct is False:
                note('raw_equivalent',group); report['raw_retry_equivalent']+=len(group); continue
            if not budget.can_claim((hi-lo)/1000) or (hi-lo)>30000:
                if fit_raw(lo,hi,group) is None:
                    note('raw_budget_deferred',group); report['raw_retry_deferred']+=len(group); continue
            candidates.append((lo,hi,group,distinct,stage))
        if len(candidates)>1 and (len(candidates)>4 or sum(hi-lo for lo,hi,*_ in candidates)>30000 or needs_acoustic_ranking([(lo,hi,g) for lo,hi,g,*_ in candidates],budget)):
            order=rank_evidence_groups([(lo,hi,g) for lo,hi,g,*_ in candidates],stream,cancel)
            lookup={(lo,hi,tuple(g)):(d,stage) for lo,hi,g,d,stage in candidates}
            candidates=[(lo,hi,g,*lookup[lo,hi,tuple(g)]) for lo,hi,g in order]
            report['raw_ranked']=True; report['raw_ranked_groups']=len(candidates)
        total_candidates=len(candidates)
        candidates=deque(candidates)
        for index in range(total_candidates):
            # Only reorder competing, affordable retries; never drop work or
            # alter budget. Once exhausted, drain in baseline order in O(n).
            choice=0
            if report['raw_ranked'] and report['raw_retry_calls']<4 and budget.can_claim(0.001) and retry_seconds < 30:
                head=candidates[0]
                # Plan with the same residual threshold and padding safety
                # rules as execution. Memoize only for this budget snapshot.
                planned_costs={}
                def context_cost(item):
                    x,y,targets=item[:3]
                    key=(x,y,tuple(targets))
                    if key not in planned_costs:
                        current=coverage.residual(targets,minimum=200)
                        seconds=(y-x)/1000
                        cost=None
                        if current:
                            if retry_seconds+seconds<=30+1e-9 and budget.can_claim(seconds):
                                cost=y-x
                            else:
                                fitted=fit_raw(x,y,current)
                                if fitted is not None:
                                    cost=fitted[1]-fitted[0]
                                    report['raw_actual_cost_trimmed']+=1
                        planned_costs[key]=cost
                        report['raw_actual_cost_estimates']+=1
                    return planned_costs[key]
                def fits(item):
                    return context_cost(item) is not None
                if fits(head):
                    choice=strategy_memory.preferred_candidate_index(
                        candidates,primary_routes,coverage.residual,context_cost,lambda:check(cancel))
                    report['adaptive_raw_memory_incomparable']+=strategy_memory.last_incomparable
                    if not choice:
                        choice=efficiency.preferred_index(candidates,primary_routes,coverage.residual,fits,lambda:check(cancel),context_cost)
                        report['adaptive_raw_efficiency_reorders']+=int(choice!=0)
                    if not choice:
                        from .recovery_retry_cost import preferred_cost_index
                        choice=preferred_cost_index(candidates,primary_routes,coverage.residual,fits,lambda:check(cancel),context_cost)
                        if choice:
                            report['adaptive_raw_cost_reorders']+=1
                            selected=candidates[choice]
                            report['adaptive_raw_cost_priority_ms']+=context_cost(head)-context_cost(selected)
                    report['adaptive_raw_history_reorders']+=int(choice!=0 and strategy_memory.last_source=='reviewed')
                    report['adaptive_raw_replay_reorders']+=int(choice!=0 and strategy_memory.last_source=='replayed')
            report['adaptive_raw_reorders']+=int(choice!=0)
            candidates.rotate(-choice)
            lo,hi,group,distinct,stage=candidates.popleft()
            candidates.rotate(choice)
            check(cancel)
            if progress: progress(85+round(14*index/max(1,total_candidates)),100,'Đối chứng PCM gốc · phần còn thiếu')
            # A newly accepted cue may resolve another target. Recheck silence
            # for any newly split residual, not the original parent interval.
            current=coverage.residual(group,minimum=100)
            if current!=group: group=live_group(group)
            note('raw_below_minimum',[(a,b) for a,b in group if b-a<200])
            report['raw_short_after_cache']+=sum(1 for a,b in group if b-a<200)
            group=[(a,b) for a,b in group if b-a>=200]
            if not group: continue
            duration=(hi-lo)/1000
            original=(lo,hi)
            fitted=None
            if report['raw_retry_calls']>=4 or retry_seconds+duration>30+1e-9 or not budget.can_claim(duration):
                fitted=fit_raw(lo,hi,group)
                if fitted is None:
                    note('raw_budget_deferred',group); report['raw_retry_deferred']+=len(group); continue
            audio=None
            if distinct is None:
                audio=_pcm(stream,lo*16,hi*16)
                view,route=recovery_view(audio)
                # Legacy checkpoints have no route metadata. Restore it only
                # when the alternate view is already being computed for retry.
                if (lo,hi) not in primary_routes and route in known_routes:
                    primary_routes[lo,hi]=route
                    report['legacy_primary_route_restored']+=1
                if route=='unusable' or not materially_distinct_view(audio,view):
                    note('raw_equivalent',group); report['raw_retry_equivalent']+=len(group); continue
            if fitted is not None:
                lo,hi=fitted
                duration=(hi-lo)/1000
                stage=context_key(lo,hi)+'-raw-v1' if checkpoint is not None else None
                cached=load_stage(checkpoint,stage,duration) if stage else None
                if cached is not None and cached[1]==language and cacheable_context_rows(cached[0],duration):
                    marker=len(result)
                    project_raw(cached[0],lo,hi,group,True)
                    observe_strategy('raw_cache',group,marker)
                    remember_raw(original,lo,hi)
                    report['raw_padding_cache_hits']+=1
                    report['raw_retry_hits']+=1
                    continue
                if audio is None:
                    # Distinctness was already established for the original context.
                    # Read only the admitted range; cached results need no PCM read.
                    report['raw_trimmed_pcm_bytes_avoided']+=(original[1]-original[0]-(hi-lo))*32
                else:
                    audio=audio[(lo-original[0])*16:(hi-original[0])*16]
            if audio is None:
                audio=_pcm(stream,lo*16,hi*16)
            check(cancel)
            if not budget.claim(duration):
                note('raw_budget_deferred',group); report['raw_retry_deferred']+=len(group); continue
            marker=len(result); route_started=perf_counter()
            report['raw_retry_calls']+=1; retry_seconds+=duration
            if fitted is not None:
                report['raw_padding_admissions']+=1
                report['raw_padding_saved_ms']+=original[1]-original[0]-(hi-lo)
            rows,_=model.transcribe(audio,language=None if language=='auto' else language,
                beam_size=min(10,max(6,opts['beam_size']+2)),patience=max(1.3,opts['patience']),
                vad_filter=False,word_timestamps=True,temperature=0.,condition_on_previous_text=False,
                no_speech_threshold=.8,hallucination_silence_threshold=None)
            materialized=[]
            for row in rows:
                check(cancel); materialized.append(row)
            check(cancel)
            if stage and cacheable_context_rows(materialized,duration):
                save_stage(checkpoint,stage,materialized,language,duration)
                if fitted is not None and materialized: remember_raw(original,lo,hi)
            memo_hit=getattr(model,'_vnvoice_last_cache_hit',False) is True
            project_raw(materialized,lo,hi,group,memo_hit)
            gain=observe_strategy('raw_decode',group,marker,perf_counter()-route_started,not memo_hit)
            route=primary_routes.get(original)
            target=sum(b-a for a,b in group)
            observation_id=digest([context_key(lo,hi),group,route])
            if not memo_hit:
                strategy_memory.observe(observation_id,route,target,gain)
                efficiency.observe(route,target,hi-lo,gain)
            if not memo_hit and route and gain>0 and report.get('verified_strategy_scope'):
                report['verified_strategy_candidates'].append(dict(id=observation_id,route=route,target=target,gain=gain,keys=[cue_key(c) for c in result[marker:]]))
        report['raw_coverage_index_queries']=coverage.queries
        report['raw_coverage_index_rebuilds']=coverage.rebuilds
        report['raw_coverage_index_cache_hits']=coverage.cache_hits
    if mode=='deep' and conflicts:
        from .conflict_verification import verify_conflicts
        report['conflict_verification']=verify_conflicts(model,stream,conflicts,result,language,budget,cancel,checkpoint=checkpoint)
    report['primary_padding_evidence_reads']=primary_padding.reads
    report['primary_padding_evidence_hits']=primary_padding.hits
    report['raw_decode_efficiency']=efficiency.report()
    report['adaptive_raw_memory']=strategy_memory.live.report()
    report['reviewed_raw_memory']=strategy_memory.reviewed.report()
    report['replayed_raw_memory']=strategy_memory.replayed.report()
    check(cancel)
    if progress:
        total=100 if mode=='deep' else max(1,len(targets))
        progress(total,total,'Hoàn tất phục hồi · duyệt lời thoại')
    remaining=residual_windows(regions,result,minimum=100)
    report['raw_improvement_ms']=max(0,report['primary_remaining_ms']-sum(b-a for a,b in remaining))
    report['final_uncovered_ms']=uncovered_ms()
    report['content_overlap_audit']=report_conflicts(conflicts)
    report.update(attempt_schema=1,context_attempted=context_attempted,
                  pcm_zero_windows=list(observations.get('pcm_zero',())),context_deferred=list(observations.get('primary_budget_deferred',())))
    report['residual_state']=summarize_residual(residual_windows(targets,result,minimum=1),observations)
    report['residual_plan']=plan_residual(report['residual_state'])
    report['raw_coverage_gain_ms']=report['primary_uncovered_ms']-report['final_uncovered_ms']
    report['coverage_gain_ms']=report['initial_uncovered_ms']-report['final_uncovered_ms']
    report.update(remaining=len(remaining),remaining_ms=sum(b-a for a,b in remaining),calls=budget.calls,audio_seconds=budget.seconds,elapsed_seconds=perf_counter()-started)
    report['spectral_evidence']={k:v-spectral_before[k] for k,v in spectral.report().items() if k!='entries'}
    return DeepGapReview(sorted(result,key=lambda c:(c.start_ms,c.end_ms)),report)
