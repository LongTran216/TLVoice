"""Recall-first, bounded-memory gap audit. Agreement is evidence, not truth."""
import math
from time import perf_counter
import wave
from contextlib import ExitStack
from collections import OrderedDict
from .asr_recovery import gaps, _norm, _shift, _timing_agreement
from .recognition_agreement import rows_key, rows_agree, row_text_agrees, joined_text
from .adaptive_asr import suspicious, confidence_score
from .asr_word_evidence import valid_word_evidence
from .recovery_decision import compare_existing, timing_review, valid_timing_rows
from .deep_gap_recovery import cacheable_context_rows


class _PCMWindowCache:
    """Exact reader-local windows, bounded across all readers by bytes and count."""
    def __init__(self, max_bytes=4*1024**2, max_entries=32):
        self.entries=OrderedDict()
        self.size=0
        self.max_bytes=max_bytes
        self.max_entries=max_entries

    def get(self, key):
        if key not in self.entries: return None
        self.entries.move_to_end(key)
        return self.entries[key]

    def put(self, key, data):
        if len(data)>self.max_bytes or self.max_entries<=0: return
        old=self.entries.pop(key,None)
        if old is not None: self.size-=len(old)
        self.entries[key]=data; self.size+=len(data)
        while self.size>self.max_bytes or len(self.entries)>self.max_entries:
            _,old=self.entries.popitem(last=False); self.size-=len(old)


def windows(rows, duration, minimum=.18, block=12.):
    for lo, hi in gaps(rows, duration, minimum):
        while hi-lo > block:
            yield lo, lo+block
            lo += block
        if hi>lo: yield lo, hi


def audit_coverage(model, original, filtered, rows, language, duration, opts, *, cancel=None, progress=None, bandpass=None, hints=None, pending=None, stereo=None, checkpoint=None, contextual=False, adaptive=False, selective=False, priority_spans=None, verification=None):
    import numpy as np
    from .speech_preprocessing import conservative_gain
    def check():
        if cancel is not None and cancel.is_set(): raise InterruptedError('Đã hủy kiểm tra lời thoại')
    started_audit=perf_counter()
    memory=OrderedDict()
    # Retain multiple exact windows across context and isolated phases,
    # without sharing transformed views or exceeding the global byte budget.
    raw_windows = _PCMWindowCache()
    def read_pcm(f, start, end):
        check()
        key = (id(f), start, end)
        cached = raw_windows.get(key) if adaptive else None
        if cached is not None:
            report['pcm_read_hits'] += 1
            report['pcm_bytes_avoided'] += len(cached)
            return cached
        f.setpos(start)
        data = f.readframes(end-start)
        if len(data) != (end-start)*f.getnchannels()*2:
            raise ValueError('PCM bị cắt cụt')
        report['pcm_reads'] += 1
        if adaptive and 0 < end-start <= 25*16000:
            raw_windows.put(key, data)
            report['pcm_cache_peak_bytes']=max(report['pcm_cache_peak_bytes'],raw_windows.size)
        return data
    def decode(f, lo, hi, gain=False, channel=None, view="mono"):
        check()
        # Contextual and isolated decoding use identical inference options.
        # Reuse only the same PCM reader, exact sample range and preprocessing;
        # never collapse raw/filtered/stereo evidence into one source.
        start=min(round(lo*16000),f.getnframes())
        end=min(round(hi*16000),f.getnframes())
        key=(id(f),start,end,bool(gain),channel)
        if adaptive and key in memory:
            memory.move_to_end(key); report['memory_hits']+=1
            return memory[key]
        result=decode_uncached(f,lo,hi,gain,channel,view)
        if adaptive:
            memory[key]=result
            if len(memory)>32: memory.popitem(last=False)
        return result
    def decode_uncached(f, lo, hi, gain=False, channel=None, view="mono"):
        from .asr_checkpoint import load_stage, save_stage
        if adaptive:
            # Persist the same exact identity as the in-memory cache across
            # contextual/isolated phases; never merge distinct PCM views.
            role = reader_roles[id(f)]
            stage=f"recall-exact-{round(lo*16000)}-{round(hi*16000)}-{role}-{int(bool(gain))}-{channel}"
        else:
            stage=f"recall-{round(lo*16000)}-{round(hi*16000)}-{view}"
        cached=load_stage(checkpoint,stage,hi-lo)
        if cached is not None and cached[1]==language:
            if cacheable_context_rows(cached[0],hi-lo):
                check(); report["cache_hits"]+=1; return cached[0]
            report["invalid_evidence_cache_hits"]+=1
        check(); start=round(lo*16000); end=round(hi*16000)
        start=min(start,f.getnframes()); end=min(end,f.getnframes())
        if end<=start: return []
        data=read_pcm(f,start,end)
        pcm=np.frombuffer(data,dtype='<i2')
        if channel is not None: pcm=pcm.reshape(-1,2)[:,channel]
        audio=pcm.astype(np.float32)/32768
        if gain: audio=conservative_gain(audio)
        report["decode_calls"]+=1
        report["decoded_seconds"]+=len(audio)/16000
        started=perf_counter()
        result,_=model.transcribe(audio,language=language,beam_size=max(5,opts['beam_size']),vad_filter=False,word_timestamps=True,temperature=0.,condition_on_previous_text=False, **(hints or {}))
        out=[]
        for s in result:
            check()
            if s.text.strip(): out.append(s)
        check()  # An empty or exhausted generator can also have been cancelled.
        report["whisper_inference_seconds"]+=perf_counter()-started
        if cacheable_context_rows(out,hi-lo):
            save_stage(checkpoint,stage,out,language,hi-lo)
        else:
            report["invalid_evidence_decodes"]+=1
        return out
    def valid(items, length):
        return bool(items) and all(0<=s.start<s.end<=length+.001 and not suspicious(s) and confidence_score(s)>=-.8 and getattr(s,"no_speech_prob",1)<.45 and _norm(s.text) and valid_word_evidence(s,length) for s in items) and all(a.end<=b.start for a,b in zip(items,items[1:]))
    # Keep only row identities, not additional ASR hypotheses, across groups.
    contextual_content_confirmed=set()
    contextual_review_routed=set()
    priority=None
    output=list(rows); report={'scanned':0,'recovered':0,'unresolved':[], 'uncertain_existing':[], 'third_pass':0, 'third_pass_recovered':0, 'empty_windows':0,'stereo_passes':0,'stereo_recovered':0,'cache_hits':0}
    report.update(gap_timing_conflicts=0, contextual_timing_conflicts=0, contextual_content_reused=0, contextual_review_reused=0, contextual_insertion_routed=0, contextual_conflict_routed=0, timing_review_candidates=[])
    report.update(completeness_diff_calls=0, completeness_conflict_skips=0, completeness_equal_skips=0, completeness_diff_reused=0)
    report.update(invalid_evidence_cache_hits=0, invalid_evidence_decodes=0)
    report.update(pcm_reads=0, pcm_read_hits=0, pcm_bytes_avoided=0, pcm_cache_peak_bytes=0)
    report.update(contextual_calls=0, contextual_reused=0, completeness_checked=0, completeness_unverified=0, possible_omissions=[], decode_calls=0, decoded_seconds=0.0, memory_hits=0, whisper_inference_seconds=0.0, adaptive_regions=0, stereo_priority_regions=0)
    # Audit all uncovered intervals, including those outside VAD. Never discard old rows here.
    check()
    targets=list(windows(rows,duration))
    from .recognition_director import strong_row, digital_silence
    report.update(selective=selective, deferred_confident=[], digital_silence_skipped=[], silent_existing=[])
    if priority_spans is not None:
        priority_spans = list(priority_spans)
    context_groups=[]; sentence_groups=[]; by_interval={}
    if contextual:
        from .completeness_asr import grouped_windows, project, missing_parts, internal_speech_gap, INSERTION_POLICY
        from .recognition_agreement import text_key
        report["omission_policy"]=INSERTION_POLICY
        context_groups=list(grouped_windows(targets,duration))
        existing=sorted((s.start,s.end) for s in rows
                        if 0<=s.start<s.end<=duration and .18<=s.end-s.start<=12)
        # Multiple captions can share an interval. Preserve each row instead
        # of silently comparing every target against the last caption.
        for s in rows:
            if 0<=s.start<s.end<=duration and .18<=s.end-s.start<=12:
                by_interval.setdefault((s.start,s.end), []).append(s)
        existing=list(dict.fromkeys(existing))
        from .speech_first import union
        speech_evidence = union(priority_spans) if priority_spans is not None else []
        if selective:
            report["internal_gap_retained"] = 0
            retained=[]
            for lo,hi in existing:
                check()
                interval_rows = by_interval[(lo,hi)]
                if all(strong_row(row) for row in interval_rows):
                    if speech_evidence and any(internal_speech_gap(row, speech_evidence, minimum=.20) for row in interval_rows):
                        report["internal_gap_retained"] += 1
                        retained.append((lo,hi))
                    else:
                        report['deferred_confident'].append({'start':lo,'end':hi})
                else: retained.append((lo,hi))
            existing=retained
        sentence_groups=list(grouped_windows(existing,duration))
    suspicious_rows=[s for s in rows if suspicious(s) and .18<=s.end-s.start<=25 and 0<=s.start<s.end<=duration]
    total=max(1,2*len(context_groups)+len(targets)+2*len(sentence_groups)+len(suspicious_rows))
    completed=0
    def status(message):
        if progress: progress(completed,total,message)
    def advance(units=1):
        nonlocal completed
        completed+=units
    def label(name,index,count,lo,hi):
        return f'{name} {index+1}/{count} · {lo:.2f}–{hi:.2f}s'

    with ExitStack() as stack:
        a=stack.enter_context(wave.open(str(original),'rb'))
        b=stack.enter_context(wave.open(str(filtered),'rb'))
        c=stack.enter_context(wave.open(str(bandpass),'rb')) if bandpass is not None else None
        st=stack.enter_context(wave.open(str(stereo),'rb')) if stereo else None
        reader_roles = {id(f):role for role,f in (('original',a),('filtered',b),('bandpass',c),('stereo',st)) if f is not None}
        if st is not None and (st.getnchannels(),st.getsampwidth(),st.getframerate(),st.getnframes())!=(2,2,16000,a.getnframes()): raise ValueError('Stereo PCM không hợp lệ')
        for f in (a,b) if c is None else (a,b,c):
            if (f.getframerate(),f.getnchannels(),f.getsampwidth())!=(16000,1,2): raise ValueError('PCM không hợp lệ')
        if a.getnframes()!=b.getnframes() or (c is not None and c.getnframes()!=a.getnframes()): raise ValueError('Sai số mẫu PCM')
        if selective:
            retained=[]
            for lo,hi in targets:
                check()
                if all(digital_silence(f,lo,hi,cancel=cancel) for f in (a,b,c,st) if f is not None):
                    report['digital_silence_skipped'].append({'start':lo,'end':hi})
                else: retained.append((lo,hi))
            targets=retained
            # Existing cues can also be hallucinations in exact-zero PCM.
            # Check the cue core, not its expanded context; keep the original
            # row for review and do not accept contextual insertions here.
            silent_intervals=set()
            candidates=set(by_interval) | {(s.start,s.end) for s in suspicious_rows}
            for lo,hi in sorted(candidates):
                check()
                if all(digital_silence(f,lo,hi,cancel=cancel) for f in (a,b,c,st) if f is not None):
                    silent_intervals.add((lo,hi))
            if silent_intervals:
                for row in rows:
                    if (row.start,row.end) in silent_intervals:
                        issue={'start':row.start,'end':row.end,'original':row.text,'reason':'exact_zero_pcm'}
                        report['silent_existing'].append(issue)
                        report['uncertain_existing'].append(dict(issue,filtered='',bandpass=''))
                report['deferred_confident']=[r for r in report['deferred_confident'] if (r['start'],r['end']) not in silent_intervals]
                suspicious_rows=[s for s in suspicious_rows if (s.start,s.end) not in silent_intervals]
                if contextual:
                    remaining=[(lo,hi) for _,_,members in sentence_groups for lo,hi in members if (lo,hi) not in silent_intervals]
                    sentence_groups=list(grouped_windows(remaining,duration))
            context_groups=list(grouped_windows(targets,duration)) if contextual else []
            total=max(1,2*len(context_groups)+len(targets)+2*len(sentence_groups)+len(suspicious_rows))
        if priority_spans is not None:
            from .verification_priority import VerificationPriority
            priority=VerificationPriority(priority_spans)
            targets=priority.ordered(targets)
            context_groups=priority.ordered(context_groups)
            sentence_groups=priority.ordered(sentence_groups)
            report['verification_priority']={'policy':'vad-supported-first; no extra omissions skipped','targets':len(targets),'vad_supported_targets':sum(priority.key(t)[0]<0 for t in targets),'context_groups':len(context_groups),'sentence_groups':len(sentence_groups)}
        if verification is not None and selective:
            # Budget only extra contextual passes; never suppress isolated gap audit.
            context_groups, deferred = verification.select('whisper_context', context_groups, lambda g:(g[0],g[1]))
            report['deferred_context_groups']=[{'start':g[0],'end':g[1]} for g in deferred]
            total=max(1,2*len(context_groups)+len(targets)+2*len(sentence_groups)+len(suspicious_rows))
        if selective and progress:
            progress(0,total,f"Đối chứng chọn lọc · hoãn {len(report['deferred_confident'])} câu tin cậy cao · bỏ qua {len(report['digital_silence_skipped'])} vùng PCM 0")
        grouped={}
        if contextual:
            # Use context on either side of every gap; never skip isolated fallback
            # on empty, conflicting or boundary-crossing hypotheses.
            for group_index,(gl,gh,members) in enumerate(context_groups):
                check()
                message=label("Đối chứng ngữ cảnh · nhóm",group_index,len(context_groups),gl,gh)
                if len(members)<2 and gh-gl<=members[0][1]-members[0][0]+.001: advance(2); continue
                gl=round(gl*16000)/16000; gh=min(a.getnframes()/16000,round(gh*16000)/16000)
                if gh<=gl: advance(2); continue
                status(message+' · 1/2 Gốc')
                first=decode(a,gl,gh,True,view="context-original")
                advance()
                status(message+' · 2/2 Giảm nhiễu')
                second=decode(b,gl,gh,view="context-filtered")
                advance()
                report['contextual_calls']+=2
                for ml,mh in members:
                    l=round(ml*16000)/16000; h=min(a.getnframes()/16000,round(mh*16000)/16000)
                    px=project(first,gl,l,h); py=project(second,gl,l,h)
                    if px and py: grouped[(l,h)]=(px,py)
        for i,(lo,hi) in enumerate(targets):
            check(); lo=round(lo*16000)/16000; hi=min(a.getnframes()/16000,round(hi*16000)/16000)
            if hi<=lo: advance(); continue
            status(label("Kiểm tra khoảng trống",i,len(targets),lo,hi))
            report['scanned']+=1
            # Cache evidence signatures only for this gap. Keep references so
            # identity cannot be reused while the cache is alive.
            signatures = {}
            def signature(items):
                k = id(items)
                if k not in signatures:
                    signatures[k] = (items, rows_key(items) or None if valid(items, hi-lo) else None)
                return signatures[k][1]
            def agrees(first, second):
                left = signature(first)
                if left is None or left != signature(second): return False
                if not _timing_agreement(first,second):
                    report['gap_timing_conflicts']+=1
                    return False
                return True
            pair=grouped.get((lo,hi))
            if pair and agrees(*pair):
                x,y=pair; report['contextual_reused']+=1
            else:
                x=decode(a,lo,hi,True,view="original"); y=decode(b,lo,hi,view="filtered")
            chosen = x if agrees(x,y) else None
            z = []; extra=[]; channel_order=[]
            order=(['bandpass'] if c is not None else [])+(['channel0','channel1'] if st is not None else [])
            profile_stereo_priority=False
            mono_samples=None
            if adaptive and chosen is None and st is not None:
                from .acoustic_director import rank_views
                def samples(f, channels):
                    start=round(lo*16000); end=round(hi*16000)
                    v=np.frombuffer(read_pcm(f,start,end),dtype='<i2').astype(np.float32)/32768
                    return v.reshape(-1,channels) if channels>1 else v
                mono_samples=samples(a,1)
                order, profile=rank_views(mono_samples,samples(st,2),bandpass=c is not None)
                profile_stereo_priority=profile['stereo_priority']
                report['adaptive_regions']+=1
                report['stereo_priority_regions']+=int(profile['stereo_priority'])
            if adaptive and chosen is None and order:
                from .background_intelligence import profile, rank_remaining
                if mono_samples is None:
                    mono_samples=np.frombuffer(read_pcm(a,round(lo*16000),round(hi*16000)),dtype='<i2').astype(np.float32)/32768
                evidence=profile(mono_samples)
                counts=report.setdefault('background_profiles',{})
                kind=evidence['kind']; counts[kind]=counts.get(kind,0)+1
                if not (st is not None and profile_stereo_priority):
                    order=rank_remaining(order,evidence)
            for view in order:
                if chosen is not None: break
                if view=='bandpass':
                    z=decode(c,lo,hi,True,view=view)
                    report['third_pass']+=1
                    chosen=next((old for old in (x,y,*extra) if agrees(old,z)),None)
                    if chosen is not None: report['third_pass_recovered']+=len(chosen)
                else:
                    ch=int(view[-1])
                    v=decode(st,lo,hi,True,channel=ch,view=view)
                    report['stereo_passes']+=1
                    chosen=next((old for old in (x,y,z,*extra) if agrees(old,v)),None)
                    extra.append(v); channel_order.append(ch)
                    if chosen is not None: report['stereo_recovered']+=len(chosen)
            if chosen is not None:
                for s in chosen:
                    words=[_shift(w,start=w.start+lo,end=min(hi,w.end+lo)) for w in (getattr(s,'words',None) or []) if 0<=w.start<w.end<=hi-lo]
                    output.append(_shift(s,start=s.start+lo,end=min(hi,s.end+lo),words=words))
                    report['recovered']+=1
            elif x or y or z or any(extra):
                if pending is not None:
                    candidates=[]
                    for view in (x,y,z,*extra):
                        if valid(view,hi-lo):
                            candidates.append([_shift(t,start=t.start+lo,end=min(hi,t.end+lo),words=[_shift(w,start=w.start+lo,end=w.end+lo) for w in (getattr(t,'words',None) or []) if 0<=w.start<w.end<=hi-lo]) for t in view])
                    pending.append((lo,hi,candidates))
                report['unresolved'].append({'start':lo,'end':hi,'original':' '.join(s.text for s in x),'filtered':' '.join(s.text for s in y),'bandpass':' '.join(s.text for s in z),'stereo':[' '.join(s.text for s in v) for v in extra], 'stereo_channels':channel_order})
            else:
                report['empty_windows']+=1
                if pending is not None:
                    pending.append((lo,hi,[]))
                    report['unresolved'].append({'start':lo,'end':hi,'original':'','filtered':'','bandpass':'','reason':'whisper_empty'})
            advance()
        if contextual:
            # Audit existing sentences in bounded contextual windows, including
            # high-confidence rows. Report insertion candidates, never rewrite text.
            for group_index,(gl,gh,members) in enumerate(sentence_groups):
                message=label("Kiểm tra nội dung trong câu · nhóm",group_index,len(sentence_groups),gl,gh)
                check(); gl=round(gl*16000)/16000; gh=min(a.getnframes()/16000,round(gh*16000)/16000)
                if gh<=gl: advance(2); continue
                status(message+' · 1/2 Gốc')
                first=decode(a,gl,gh,True,view="context-original")
                advance()
                status(message+' · 2/2 Giảm nhiễu')
                second=decode(b,gl,gh,view="context-filtered")
                advance()
                report['contextual_calls']+=2
                for lo,hi in members:
                    check(); count=len(by_interval[(lo,hi)])
                    report['completeness_checked']+=count
                    px=project(first,gl,lo,hi); py=project(second,gl,lo,hi)
                    if not px or not py or not valid(px,hi-lo) or not valid(py,hi-lo):
                        report["completeness_unverified"]+=count
                        continue
                    tx=joined_text(px); ty=joined_text(py)
                    norm_x,norm_y=_norm(tx),_norm(ty)
                    if norm_x!=norm_y or not rows_agree(px,py):
                        # Conflicting views cannot establish an insertion, regardless
                        # of the edit script. Skip all quadratic diffs in this group.
                        report['completeness_unverified']+=count
                        report['completeness_conflict_skips']+=count
                        continue
                    if not _timing_agreement(px,py):
                        report['contextual_timing_conflicts']+=count
                        report['completeness_unverified']+=count
                        continue
                    differences={}
                    lexical_candidate=text_key(tx)
                    for old in by_interval[(lo,hi)]:
                        check()
                        norm_old=text_key(old.text)
                        if lexical_candidate==norm_old:
                            report['completeness_equal_skips']+=1
                            # Classify content and timing independently, then
                            # reuse reliable contextual views in selective mode.
                            decisions=[compare_existing(old,v,lo) for v in (px,py)]
                            if all(d in ('agreement','timing_conflict') for d in decisions):
                                if selective: contextual_content_confirmed.add(id(old))
                                if 'timing_conflict' in decisions:
                                    report['timing_review_candidates'].append(timing_review(old,'context_agrees_text_not_timing',px,lo))
                            else:
                                report['completeness_unverified']+=1
                            continue
                        if norm_old in differences:
                            report['completeness_diff_reused']+=1
                            missing=list(differences[norm_old])
                        else:
                            report['completeness_diff_calls']+=1
                            missing=missing_parts(old.text,tx)
                            if len(differences)<32: differences[norm_old]=tuple(missing)
                        if not missing: report['completeness_unverified']+=1
                        if missing:
                            from .omission_evidence import POLICY, verify_insertion
                            report['native_insertion_policy']=POLICY
                            evidence,anchor_status=verify_insertion(old,px,py,lo,speech_evidence)
                            report['possible_omissions'].append(dict(start=lo,end=hi,original=old.text,candidate=tx,missing=missing,reason='contextual_insertion_agreement',native_anchor_status=anchor_status,native_anchors=evidence or []))
                            key='native_insertion_confirmed' if evidence else 'native_insertion_review_only'
                            report[key]=report.get(key,0)+1
                        # In selective mode, reuse two agreeing contextual views
                        # only with substantial VAD support and valid intervals.
                        # Insertion candidates still require CTC; other conflicts
                        # remain explicit human-review issues. Never replace text.
                        if (selective and priority is not None and priority.key((lo,hi))[1]<=-.5
                                and valid_timing_rows([old]) and valid_timing_rows(px) and valid_timing_rows(py)
                                and id(old) not in contextual_review_routed):
                            if missing and language=='zh':
                                contextual_review_routed.add(id(old))
                                report['contextual_insertion_routed']+=1
                            elif not missing:
                                contextual_review_routed.add(id(old))
                                report['contextual_conflict_routed']+=1
                                report['uncertain_existing'].append(dict(start=lo,end=hi,original=old.text,candidate=tx,reason='contextual_content_conflict'))
        for i,s in enumerate(suspicious_rows):
            check()
            status(label("Kiểm tra câu nghi vấn",i,len(suspicious_rows),s.start,s.end))
            if id(s) in contextual_content_confirmed:
                report['contextual_content_reused']+=1
                advance()
                continue
            if id(s) in contextual_review_routed:
                report['contextual_review_reused']+=1
                advance()
                continue
            fresh=decode(b,s.start,s.end,view="filtered")
            if valid(fresh,s.end-s.start) and row_text_agrees(fresh,s.text):
                decision=compare_existing(s,fresh,s.start)
                if decision=='timing_conflict':
                    report['timing_review_candidates'].append(timing_review(s,'isolated_agrees_text_not_timing',fresh,s.start))
                elif decision=='invalid':
                    report['uncertain_existing'].append(dict(start=s.start,end=s.end,original=s.text,reason='invalid_timing_evidence'))
            elif row_text_agrees(fresh,s.text):
                report['uncertain_existing'].append(dict(start=s.start,end=s.end,original=s.text,reason='weak_same_text_evidence'))
            else:
                report['uncertain_existing'].append({'start':s.start,'end':s.end,'original':s.text,'filtered':' '.join(t.text for t in fresh),'bandpass':' '.join(t.text for t in decode(c,s.start,s.end,True,view="bandpass")) if c is not None else ''})
            advance()
    if progress: progress(total,total,"Hoàn tất kiểm tra độ bao phủ lời thoại")
    report["coverage_wall_seconds"]=perf_counter()-started_audit
    return sorted(output,key=lambda s:s.start),report
