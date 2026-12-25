"""Bounded CPU recognition policy. Never changes the selected model."""
import math

RETRY_PLANNING_POLICY = "rc1061-shared-admission-v1"


def policy(mode, model, beam=5):
    if mode not in ('manual', 'fast', 'balanced', 'precise', 'adaptive'):
        raise ValueError('Invalid ASR mode')
    from .resource_runtime import cpu_budget
    threads = cpu_budget()
    heavy = model in ('large-v3', 'large-v3-turbo', 'medium')
    beams = {'manual': beam, 'fast': 2, 'balanced': 4 if heavy else 5,
             'precise': 6, 'adaptive': 3 if heavy else 4}
    return dict(cpu_threads=threads, beam_size=max(1,min(10,int(beams[mode]))),
                patience=1.3 if mode=='precise' else 1.0)


def confidence_score(s):
    value=getattr(s,"avg_logprob",None)
    return value if isinstance(value,(float,int)) and math.isfinite(value) else -math.inf


def suspicious(s):
    from .recognition_loop_guard import loop_risk
    if loop_risk(getattr(s,'text',None)):return True
    score=getattr(s,'avg_logprob',0)
    compression=getattr(s,'compression_ratio',0)
    silence=getattr(s,'no_speech_prob',0)
    from .asr_word_evidence import valid_word_evidence
    if getattr(s,'words',None) is not None and not valid_word_evidence(s): return True
    probs=[getattr(w,'probability',None) for w in getattr(s,'words',None) or []]
    valid=[p for p in probs if isinstance(p,(float,int)) and math.isfinite(p) and 0<=p<=1]
    weak_words=len(valid)>=2 and sum(p<.35 for p in valid)*2>=len(valid)
    return (weak_words or not all(isinstance(v,(int,float)) and math.isfinite(v) for v in (score,compression,silence)) or not 0<=silence<=1 or compression<0 or score>0 or score < -1.0 or compression > 2.4 or (silence > .6 and score < -.5))


def retry_segments(model, wav, segments, language, opts, duration, cancel=None, progress=None, hints=None, *, inference=None, report=None):
    """Re-decode isolated uncertain spans using the SAME loaded model.
    Preserve original if candidate is empty, overlaps, or lacks score improvement.
    """
    from contextlib import nullcontext
    from .inference_director import BudgetExhausted
    from .precision_asr import valid_interval
    from .asr_recovery import _shift as updated
    from .recognition_agreement import text_agrees
    import wave
    import numpy as np
    chosen = list(segments)
    candidates = [i for i,s in enumerate(chosen) if valid_interval(s.start,s.end) and suspicious(s) and 0.3 <= s.end-s.start <= 25]
    def rank(i):
        return confidence_score(chosen[i])
    candidates.sort(key=rank)
    eligible=len(candidates)
    limit = min(100, max(1,len(chosen)//4))
    stats=report if report is not None else {}
    stats.update(eligible=eligible,planned=0,calls=0,accepted=0,deferred=eligible,
                 budget_denied=0,infeasible=0,padding_reduced=0,budget_deferred=0,
                 planned_samples=0,decoded_samples=0,shared_budget_limited=False,
                 shared_budget_deferred=0)
    if cancel is not None and cancel.is_set():
        raise InterruptedError('Tác vụ nhận dạng đã bị hủy')
    if not candidates:
        return chosen
    budget = max(0., min(120., duration*.2))
    budget_samples = int(budget*16000)
    # The task-wide director may already have spent part of its allowance.
    # Plan against that remaining audio before assigning the scarce cue slots.
    # For a fully exhausted director preserve normal denial accounting at the
    # attempt boundary (and never call the model).
    planning_samples = budget_samples
    if inference is not None:
        shared = inference.remaining_audio()
        if math.isfinite(shared):
            shared_samples = max(0, math.floor(shared*16000))
            stats['shared_budget_limited'] = shared_samples < budget_samples
            if shared_samples > 0:
                planning_samples = min(budget_samples, shared_samples)
    stats['planning_samples_limit'] = planning_samples
    def sample_cost(lo,hi):
        return max(0,int(hi*16000)-int(lo*16000))
    with wave.open(str(wav), "rb") as stream:
        if (stream.getframerate(), stream.getnchannels(), stream.getsampwidth()) != (16000, 1, 2):
            raise ValueError("Cần PCM mono 16 kHz 16-bit")
        # Filter impossible windows BEFORE applying the cue quota. A long or
        # overlapping low-confidence cue must not starve a feasible shorter cue.
        available=min(duration,stream.getnframes()/16000)
        feasible=[]
        for i in candidates:
            if cancel is not None and cancel.is_set():
                raise InterruptedError('Tác vụ nhận dạng đã bị hủy')
            old=chosen[i]
            prev=chosen[i-1] if i else None
            nxt=chosen[i+1] if i+1<len(chosen) else None
            if (old.start<0 or old.end>available or sample_cost(old.start,old.end)>budget_samples
                    or (prev is not None and (not valid_interval(prev.start,prev.end) or prev.end>old.start))
                    or (nxt is not None and (not valid_interval(nxt.start,nxt.end) or nxt.start<old.end))):
                stats['infeasible']+=1
                continue
            lo=max(0.,old.start-.2,prev.end if prev is not None else 0.)
            hi=min(available,old.end+.2,nxt.start if nxt is not None else available)
            feasible.append((i,lo,hi))
        selected=[]
        selected_bounds={}
        remaining=planning_samples
        def incremental_cost(i,lo,hi):
            cost=sample_cost(lo,hi)
            # Adjacent windows may share optional padding. Charge the union,
            # not both copies; the later split preserves both speech cores.
            for neighbor in (i-1,i+1):
                if neighbor in selected_bounds:
                    l,h=selected_bounds[neighbor]
                    cost-=sample_cost(max(lo,l),min(hi,h))
            return max(0,cost)
        for i,lo,hi in feasible:
            if len(selected)>=limit:
                break
            if cancel is not None and cancel.is_set():
                raise InterruptedError('Tác vụ nhận dạng đã bị hủy')
            if incremental_cost(i,lo,hi)>remaining:
                # Context padding is optional, but the original speech is not.
                core_lo,core_hi=chosen[i].start,chosen[i].end
                if incremental_cost(i,core_lo,core_hi)>remaining:
                    stats['budget_deferred']+=1
                    if stats['shared_budget_limited']:
                        stats['shared_budget_deferred']+=1
                    continue
                lo,hi=core_lo,core_hi
                stats['padding_reduced']+=1
            remaining-=incremental_cost(i,lo,hi)
            selected_bounds[i]=(lo,hi)
            selected.append((i,lo,hi))
        candidates=[i for i,_,_ in selected]
        stats.update(planned=len(candidates),deferred=eligible-len(candidates))
        # Group adjacent selected cues without crossing their boundaries.
        windows=[]
        for i,lo,hi in sorted(selected):
            old=chosen[i]
            if windows and i==windows[-1][0]+1 and lo<windows[-1][2]:
                j,prev_lo,prev_hi=windows[-1]
                if chosen[j].end<=old.start:
                    cut=max(lo,min(prev_hi,(chosen[j].end+old.start)/2))
                    windows[-1]=(j,prev_lo,cut)
                    lo=cut
            windows.append((i,lo,hi))
        # Joining may add intervening audio. Reserve that cost before merging,
        # otherwise a valid selection could later be rejected as one large group.
        slack=planning_samples-sum(sample_cost(lo,hi) for _,lo,hi in windows)
        groups=[]
        for item in windows:
            i,lo,hi=item
            if (groups and i==groups[-1][-1][0]+1 and lo>=groups[-1][-1][2]
                    and lo-groups[-1][-1][2]<=.6 and hi-groups[-1][0][1]<=min(25.,budget)
                    and sample_cost(groups[-1][-1][2],lo)<=slack):
                slack-=sample_cost(groups[-1][-1][2],lo)
                groups[-1].append(item)
            else:
                groups.append([item])
        groups.sort(key=lambda g:min(rank(i) for i,_,_ in g))
        stats.update(planned_groups=len(groups),grouped_cues=sum(len(g) for g in groups if len(g)>1),unmatched=0,
                     planned_samples=sum(sample_cost(g[0][1],g[-1][2]) for g in groups))
        done=0
        for group in groups:
            if cancel is not None and cancel.is_set():
                raise InterruptedError('Tác vụ nhận dạng đã bị hủy')
            if progress: progress(done,len(candidates),'Kiểm tra lại đoạn nghi vấn')
            if cancel is not None and cancel.is_set():
                raise InterruptedError('Tác vụ nhận dạng đã bị hủy')
            done+=len(group)
            lo,hi=group[0][1],group[-1][2]
            if sample_cost(lo,hi)>budget_samples:
                stats['deferred']+=len(group)
                continue
            start=int(lo*16000); lo=start/16000
            stream.setpos(min(start, stream.getnframes()))
            count=max(0,min(stream.getnframes(),int(hi*16000))-start)
            data=stream.readframes(count)
            if len(data)!=count*2: raise ValueError('PCM bị cắt cụt')
            if not count:
                stats['deferred']+=len(group)
                continue
            audio=np.frombuffer(data,dtype='<i2').astype(np.float32)/32768
            try:
                with inference.attempt('whisper_retry',len(audio)/16000) if inference is not None else nullcontext():
                    budget_samples-=len(audio)
                    stats['calls']+=1
                    stats['decoded_samples']+=len(audio)
                    result,_=model.transcribe(audio,language=language,
                        beam_size=min(10,max(5,opts['beam_size']+2)),patience=1.3,
                        vad_filter=False,word_timestamps=True,temperature=0.,condition_on_previous_text=False, **(hints or {}))
                    fresh=[]
                    for seg in result:
                        if cancel is not None and cancel.is_set():
                            raise InterruptedError('Tác vụ nhận dạng đã bị hủy')
                        if seg.text.strip(): fresh.append(seg)
            except BudgetExhausted:
                stats['budget_denied']+=len(group)
                stats['deferred']+=len(group)
                continue
            # Require one unambiguous candidate within each original window.
            for i,left,right in group:
                matches=[seg for seg in fresh if valid_interval(seg.start,seg.end) and seg.start>=0
                         and seg.start+lo>=left-.001 and seg.end+lo<=right+.001]
                if (len(matches)!=1 or (len(group)==1 and len(fresh)!=1)
                        or any(seg is not matches[0] and valid_interval(seg.start,seg.end)
                               and seg.start+lo<right-.001 and seg.end+lo>left+.001 for seg in fresh)):
                    stats['unmatched']+=1
                    continue
                seg=matches[0]
                if suspicious(seg) or not math.isfinite(confidence_score(seg)) or (math.isfinite(rank(i)) and confidence_score(seg)<rank(i)+.15) or not text_agrees(seg.text,chosen[i].text):
                    continue
                native_words=getattr(seg,'words',None) or []
                # Never accept a partial word list created by clipping a candidate.
                if any(not (seg.start<=w.start<w.end<=seg.end and w.end<=len(audio)/16000
                            and left-.001<=w.start+lo<w.end+lo<=right+.001) for w in native_words):
                    continue
                words=[updated(w,start=w.start+lo,end=w.end+lo) for w in native_words]
                chosen[i]=updated(seg,start=seg.start+lo,end=seg.end+lo,words=words)
                stats['accepted']+=1
    if progress and candidates: progress(len(candidates),len(candidates),'Đã kiểm tra các đoạn nghi vấn')
    if cancel is not None and cancel.is_set():
        raise InterruptedError('Tác vụ nhận dạng đã bị hủy')
    return chosen
