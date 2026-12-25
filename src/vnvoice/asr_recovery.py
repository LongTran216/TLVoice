"""Bounded second-pass recovery. VAD is evidence, not a transcript oracle."""
import math
import re
import unicodedata
import wave
from dataclasses import replace, is_dataclass
from .recognition_agreement import rows_agree, text_agrees, POLICY as AGREEMENT_POLICY


def glossary_options(text):
    terms = list(dict.fromkeys(t.strip() for t in re.split(r'[,;，；\n]+', text or '') if t.strip()))
    if len(terms)>80 or any(len(t)>80 for t in terms) or len(', '.join(terms))>600:
        raise ValueError('Từ điển ASR tối đa 80 mục, tổng 600 ký tự')
    return {'hotwords': ', '.join(terms)} if terms else {}


def gaps(segments, duration, minimum=.65):
    from .precision_asr import valid_interval
    end=0.
    # Filter before sorting: NaN is unordered and can conceal a real gap.
    valid = (s for s in segments if valid_interval(s.start, s.end))
    for s in sorted(valid,key=lambda x:x.start):
        lo=max(0.,min(duration,s.start)); hi=min(duration,s.end)
        if lo-end>=minimum: yield end,lo
        end=max(end,hi)
    if duration-end>=minimum: yield end,duration


def _shift(obj, **kw):
    if is_dataclass(obj): return replace(obj,**kw)
    if hasattr(obj,'_replace'): return obj._replace(**kw)
    from types import SimpleNamespace
    return SimpleNamespace(**(vars(obj)|kw))


def _norm(text):
    return ''.join(c.casefold() for c in unicodedata.normalize('NFC', text) if c.isalnum())


def _timing_agreement(one, two, tolerance=.35):
    """Compare shared text boundaries, including internal word boundaries.

    Different segmentation is allowed; only identical normalized prefix
    positions are comparable. No new timestamps are inferred.
    """
    from .asr_word_evidence import valid_word_evidence, finite_number
    def boundaries(rows):
        out={}; offset=0; previous_end=0.
        for row in rows:
            if not valid_word_evidence(row, require_probability=False): return None
            if not all(finite_number(getattr(row,k,None)) for k in ('start','end')): return None
            if not previous_end<=row.start<row.end: return None
            previous_end=row.end
            tokens=getattr(row, 'words', None) or [row]
            if any(not row.start<=t.start<t.end<=row.end for t in tokens): return None
            # Compare both segment and lexical evidence, without overwriting
            # a native word boundary with an enclosing segment boundary.
            start=offset
            for token in tokens:
                text=_norm(getattr(token, 'word', getattr(token, 'text', '')))
                if not text: continue
                out[(offset, 'start', 'word')]=token.start
                offset+=len(text)
                out[(offset, 'end', 'word')]=token.end
            if offset-start != len(_norm(row.text)): return None
            if offset>start:
                out[(start, 'start', 'segment')]=row.start
                out[(offset, 'end', 'segment')]=row.end
        return out,offset
    if not one or not two or not finite_number(tolerance) or tolerance<0:
        return False
    if any(not isinstance(getattr(r,'text',None),str) for r in [*one,*two]): return False
    text="".join(_norm(r.text) for r in one)
    if not text or text!="".join(_norm(r.text) for r in two) or not rows_agree(one,two): return False
    a,b=boundaries(one),boundaries(two)
    if a is None or b is None or a[1]!=len(text) or b[1]!=len(text): return False
    a,b=a[0],b[0]
    common=a.keys() & b.keys()
    return bool(common) and all(abs(a[k]-b[k])<=tolerance+1e-9 for k in common)



def recover_gaps(model, wav, segments, language, duration, opts, *, gate=None, cancel=None, progress=None, fraction=.2, max_candidates=12, speech_spans=None, inference=None, report=None, checkpoint=None):
    """Scan uncovered spans in bounded blocks; accept only stable, scored hypotheses.

    No prompt bias for gap recovery. Two settings of one model are not independent engines.
    """
    import numpy as np
    from contextlib import nullcontext
    from .inference_director import BudgetExhausted
    stats = report if report is not None else {}
    stats.update(calls=0, audio_seconds=0., budget_denied=0, accepted=0, pass_hits=0, saved_audio_seconds=0., distinct_beam_adjustments=0, cache_only_probes=0,
                 planned=0, checked=0, new_candidates=0, deferred=0, unresolved=0,
                 deferred_regions=[], unresolved_regions=[], status="disabled",
                 tight_retry_queued=0, tight_retry_checked=0, tight_retry_accepted=0,
                 tight_retry_deferred=0, tight_retry_blocked_hits=0,
                 digital_silence_skipped=0, digital_silence_samples=0, digital_silent_rows_rejected=0)
    budget=min(180., 2*duration, max(6., duration*fraction)) if fraction > 0 else 0.
    candidates=[]; context_bounds={}; output=list(segments); attempted=0.; decoded=0; accepted=0
    from .precision_asr import valid_interval
    from .interval_geometry import OccupiedIndex, residual_groups
    occupied=OccupiedIndex((s.start,s.end) for s in output if valid_interval(s.start,s.end))
    def check():
        if cancel is not None and cancel.is_set(): raise InterruptedError('Đã hủy ASR')
    check()
    if budget <= 0 or max_candidates <= 0:
        return sorted(output,key=lambda s:s.start)
    if gate is None and speech_spans is None:
        from .voice_classifier import SpeechGate
        gate=SpeechGate()
    with wave.open(str(wav),'rb') as f:
        if (f.getframerate(),f.getnchannels(),f.getsampwidth())!=(16000,1,2): raise ValueError('Cần PCM mono 16 kHz')
        duration=min(duration,f.getnframes()/16000)
        def read(a,b):
            start=max(0,min(f.getnframes(),round(a*16000)))
            end=max(start,min(f.getnframes(),round(b*16000)))
            f.setpos(start)
            data=f.readframes(end-start)
            if len(data)!=(end-start)*2: raise ValueError('PCM bị cắt cụt')
            return np.frombuffer(data,dtype='<i2').astype(np.float32)/32768
        if speech_spans is not None:
            from .speech_first import union, RATE
            # Preserve original speech-island context while scheduling only
            # residuals. A sweep over conservative occupied sample bounds
            # avoids repeatedly scanning all cues for each speech island.
            coverage=union((math.floor(x*RATE+1e-8),math.ceil(y*RATE-1e-8)) for x,y in occupied.spans)
            targets=union((max(0,a),min(b,int(duration*RATE))) for a,b in speech_spans)
            for (left,right),residuals in residual_groups(targets,coverage,3200):
                check()
                for a,b in residuals:
                    short=b-a<.65*RATE
                    while a<b:
                        stop=min(b,a+15*RATE)
                        # Keep a final 1–3199 sample tail in a legal window,
                        # rather than silently abandoning speech evidence.
                        if 0<b-stop<3200: stop=b-3200
                        if stop-a>=3200:
                            pair=(a/RATE,stop/RATE)
                            candidates.append(pair)
                            if short: context_bounds[pair]=(left/RATE,right/RATE)
                        a=stop
        else:
            for lo,hi in gaps(segments,duration):
                while lo<hi:
                    check(); end=min(lo+15,hi)
                    origin=math.ceil(lo*16000-1e-8)/16000
                    stop_sample=math.floor(end*16000+1e-8)/16000
                    audio=read(origin,max(origin,stop_sample))
                    for a,b in gate(audio):
                        a=max(0,int(a)); b=min(len(audio),int(b))
                        if b-a>=6400:
                            start=origin+a/16000; stop=origin+b/16000
                            candidates.append((start,stop))
                    lo=end
        # Anchor offsets to the actual PCM samples; never shift by a fractional
        # sample or admit timestamps outside the decoded interval.
        candidates=[(math.ceil(a*16000-1e-8)/16000, math.floor(b*16000+1e-8)/16000) for a,b in candidates]
        # Deduplicate exact candidate windows without merging distinct gates.
        candidates=list(dict.fromkeys(candidates))
        stats["planned"]=len(candidates)
        stats["status"]="running"
        # Prefer compact speech windows; avoid spending the entire budget on one long gap.
        candidates.sort(key=lambda p:(min(abs(p[1]-p[0]-3),12),p[0]))
        # Subtract accepted coverage in sample coordinates before spending ASR
        # budget. A partially covered gate may leave two disjoint fragments.
        from collections import deque
        pending=deque((a,b,*context_bounds.get((a,b),(a,b)),False) for a,b in candidates)
        minimum=3200 if speech_spans is not None else 6400
        cache_only_probes = 0
        def note(kind, lo, hi, reason):
            stats[kind] += 1
            if len(stats[kind+'_regions']) < 512:
                stats[kind+'_regions'].append(dict(start=lo,end=hi,reason=reason))
        def defer_remaining(reason):
            for lo,hi,_,_,tight in pending:
                if tight: stats["tight_retry_deferred"]+=1
                note('deferred',lo,hi,reason)
            pending.clear()
        while pending:
            check()
            a,b,outer_a,outer_b,tight=pending.popleft()
            if checkpoint is None and inference is not None and inference.remaining_audio() <= 0:
                stats["budget_denied"]+=1
                if tight: stats["tight_retry_deferred"]+=1
                note("deferred",a,b,"shared_budget")
                defer_remaining("shared_budget")
                break
            check()
            from .speech_first import union
            start=round(a*16000); stop=round(b*16000)
            covered=union((max(start,math.floor(x*16000+1e-8)),
                           min(stop,math.ceil(y*16000-1e-8)))
                          for x,y in occupied.visible(a,b))
            if covered:
                fragments=[(x/16000,y/16000,outer_a,outer_b,tight)
                           for _, fragments_ in residual_groups([(start,stop)],covered,minimum) for x,y in fragments_]
                pending.extendleft(reversed(fragments))
                continue
            # Short residuals lose phonetic context when cut at occupied cues.
            # Borrow at most 250 ms per side from the original gate, never
            # commit context words, and charge both passes for the full input.
            target_a,target_b=a,b
            if not tight and b-a<.65 and (a>outer_a or b<outer_b):
                ca=max(outer_a,a-.25); cb=min(outer_b,b+.25)
                if attempted+2*(cb-ca)<=budget and (inference is None or 2*(cb-ca)<=inference.remaining_audio()):
                    a,b=ca,cb
            length=b-a
            if length<=0: continue
            if checkpoint is None and attempted+2*length>budget:
                if tight: stats['tight_retry_deferred']+=1
                note('deferred',target_a,target_b,'audio_budget')
                continue
            if checkpoint is not None and (stats['new_candidates'] >= max_candidates or attempted >= budget or
                    (inference is not None and inference.remaining_audio() <= 0)):
                # A depleted job may replay evidence, but never hash an entire
                # long recording just to discover that all later windows miss.
                if cache_only_probes >= max_candidates:
                    stats['budget_denied'] += 1
                    if tight: stats['tight_retry_deferred']+=1
                    note('deferred',target_a,target_b,'cache_probe_limit')
                    defer_remaining('cache_probe_limit')
                    break
                cache_only_probes += 1
                stats['cache_only_probes'] = cache_only_probes
            audio=read(a,b)
            if not audio.size: continue
            length=len(audio)/16000
            # Test the actual target, not borrowed context. A VAD interval
            # can contradict the PCM. Do not let two matching hallucinations
            # admit text on exact digital zero, including old pass-cache hits.
            lo=round(target_a*16000)-round(a*16000)
            hi=round(target_b*16000)-round(a*16000)
            if 0<=lo<hi<=len(audio) and not np.any(audio[lo:hi]):
                stats['digital_silence_skipped']+=1
                stats['digital_silence_samples']+=hi-lo
                note('unresolved',target_a,target_b,'vad_pcm_zero_conflict')
                if progress: progress(attempted,max(budget,.001),'VAD mâu thuẫn PCM bằng 0 · giữ vùng để duyệt')
                continue
            if checkpoint is None and inference is not None and 2*length>inference.remaining_audio():
                stats["budget_denied"]+=1
                if tight: stats["tight_retry_deferred"]+=1
                note("deferred",target_a,target_b,"shared_budget")
                continue
            from .speech_preprocessing import conservative_gain
            new_candidate=False
            projection_blocked=False
            def run(beam, samples):
                nonlocal attempted, new_candidate
                if not new_candidate and stats['new_candidates'] >= max_candidates:
                    raise BudgetExhausted('candidate_limit')
                with inference.attempt('whisper_gap',length) if inference is not None else nullcontext():
                    if not new_candidate:
                        stats['new_candidates']+=1
                        new_candidate=True
                    attempted+=length
                    stats['calls']+=1
                    stats['audio_seconds']+=length
                    rows,_=model.transcribe(samples,language=language,beam_size=beam,vad_filter=False,word_timestamps=True,temperature=0.,condition_on_previous_text=False)
                    result=[]
                    for s in rows:
                        check()
                        if s.text.strip(): result.append(s)
                    check()
                    return result
            from .asr_word_evidence import valid_word_evidence, finite_number
            def good(s):
                if not valid_word_evidence(s, len(audio)/16000, require_probability=False): return False
                if not all(finite_number(getattr(s,k,None)) for k in ("start","end","avg_logprob","no_speech_prob")): return False
                compression=getattr(s,"compression_ratio",0)
                if not finite_number(compression) or not 0<=compression<=2.4 or not 0<=s.no_speech_prob<.35 or s.avg_logprob>0: return False
                if any(not s.start<=w.start<w.end<=s.end for w in (getattr(s,"words",None) or [])): return False
                text=_norm(s.text)
                short=(speech_spans is not None and language=='zh' and text in ('啊','呀','哦','嗯','喂','哎','唉','哈','嘿','呃','哼','不','好','是','对','行','滚','走') and s.avg_logprob>=-.3 and s.no_speech_prob<.15)
                return (0<=s.start<s.end<=length and math.isfinite(s.avg_logprob) and s.avg_logprob>=-.65 and s.no_speech_prob<.35 and getattr(s,'compression_ratio',0)<=2.4 and (len(text)>=2 or short))
            def valid_group(rows):
                return bool(rows) and all(good(s) for s in rows) and all(x.end<=y.start for x,y in zip(rows,rows[1:]))
            def project(rows):
                if not valid_group(rows): return []
                if (a,b)==(target_a,target_b): return rows
                lo,hi=(round(target_a*16000)-round(a*16000))/16000,(round(target_b*16000)-round(a*16000))/16000
                selected=[]
                for s in rows:
                    if s.end<=lo or s.start>=hi: continue
                    if lo<=s.start and s.end<=hi:
                        selected.append(s); continue
                    words=getattr(s,"words",None) or []
                    # A crossing token cannot be split without acoustic evidence.
                    if not words or any(w.start<lo<w.end or w.start<hi<w.end for w in words):
                        return []
                    kept=[w for w in words if lo<=w.start<w.end<=hi]
                    if not kept: continue
                    selected.append(_shift(s,start=kept[0].start,end=kept[-1].end,
                                           text=''.join(w.word for w in kept).strip(),words=kept))
                return selected if valid_group(selected) else []
            beam1 = max(2, opts['beam_size'])
            beam2 = min(10, max(5, opts['beam_size'] + 2))
            if beam2 == beam1:
                beam2 = 8
                stats['distinct_beam_adjustments'] += 1

            # Parent namespace binds model, source, upstream evidence and verifier.
            # Bind each projected pass to exact samples and both target boundaries.
            def pass_key(beam, samples, prior):
                if checkpoint is None or prior is None or not isinstance(language, str):
                    return None
                from hashlib import sha256
                h = sha256(memoryview(samples).cast('B'))
                h.update(repr(('gap-v1', language, beam, a, b, target_a, target_b,
                               speech_spans is not None, prior)).encode())
                return h.hexdigest()

            def replay(beam, samples, prior):
                nonlocal projection_blocked
                check()
                key = pass_key(beam, samples, prior)
                if key:
                    from .asr_checkpoint import load_stage
                    hit = load_stage(checkpoint, 'gap-pass-'+key, length, upstream=key)
                    if hit and hit[1] == language and hit[0] and project(hit[0]) == hit[0]:
                        check()
                        stats['pass_hits'] += 1
                        stats['saved_audio_seconds'] += length
                        return hit[0], None
                can_retry = (prior == "primary" and speech_spans is not None and not tight
                             and (a,b)!=(target_a,target_b))
                if key and can_retry:
                    blocked = load_stage(checkpoint, 'gap-blocked-'+key, length, upstream=key)
                    if blocked and blocked[1] == language and valid_group(blocked[0]) and not project(blocked[0]):
                        check()
                        projection_blocked = True
                        stats['tight_retry_blocked_hits'] += 1
                        stats['saved_audio_seconds'] += length
                        return [], None
                if checkpoint is not None:
                    needed = length * (2 if prior == 'primary' else 1)
                    if attempted + needed > budget or (inference is not None and needed > inference.remaining_audio()):
                        raise BudgetExhausted('whisper_gap')
                raw = run(beam, samples)
                projected = project(raw)
                # Only retry a demonstrably blocked projection, never a weak,
                # empty or disagreeing hypothesis. Explicit VAD islands provide
                # a known target; the legacy gap detector keeps its contract.
                if can_retry and valid_group(raw) and not projected:
                    projection_blocked = True
                    # Keep only structurally validated *raw* evidence, in a
                    # separate namespace that cannot be read as accepted text.
                    if key and all(valid_word_evidence(r, length) for r in raw):
                        from .asr_checkpoint import save_stage
                        check()
                        save_stage(checkpoint, 'gap-blocked-'+key, raw, language, length, upstream=key)
                return projected, key

            def persist(key, rows):
                if key and all(valid_word_evidence(r, length) for r in rows):
                    from .asr_checkpoint import save_stage
                    check()
                    save_stage(checkpoint, 'gap-pass-'+key, rows, language, length, upstream=key)

            try:
                one, first_key = replay(beam1, audio, 'primary')
                decoded += 1
                two = []
                first_valid = valid_group(one)
                if projection_blocked:
                    # Append behind all initial candidates. A tight retry is
                    # separate charged work, not a third vote on the same PCM.
                    pending.append((target_a,target_b,target_a,target_b,True))
                    stats['tight_retry_queued']+=1
                    if progress: progress(attempted,max(budget,.001),'Thử lại vùng thiếu không mượn ngữ cảnh')
                    continue
                if first_valid:
                    persist(first_key, one)
                    prior = 'confirmation'
                    if checkpoint is not None:
                        from .asr_checkpoint import rows_digest
                        prior = rows_digest(one, length)
                    two, second_key = replay(beam2, conservative_gain(audio), prior)
                    # Valid disagreement is reusable evidence, not accepted text.
                    # Re-evaluate agreement on every replay; empty/invalid results
                    # remain uncached so a later attempt can investigate them.
                    if valid_group(two): persist(second_key, two)
            except BudgetExhausted as exc:
                reason = 'candidate_limit' if str(exc)=='candidate_limit' else 'inference_budget'
                if reason != 'candidate_limit': stats['budget_denied']+=1
                if tight: stats['tight_retry_deferred']+=1
                note('deferred',target_a,target_b,reason)
                if checkpoint is not None:
                    continue
                defer_remaining(reason)
                break
            stats['checked']+=1
            if tight: stats['tight_retry_checked']+=1
            added=False
            if (first_valid and valid_group(two)
                    and ''.join(_norm(s.text) for s in one)==''.join(_norm(s.text) for s in two)
                    and abs(one[0].start-two[0].start)<=.35 and abs(one[-1].end-two[-1].end)<=.35
                    and _timing_agreement(one,two)):
                # Never append a recovered hypothesis over an existing or
                # previously accepted cue, even when VAD windows overlap.
                added=False
                from .acoustic_recovery_views import contains_signal
                for s in two:
                    if not contains_signal(audio,s.start,s.end):
                        stats['digital_silent_rows_rejected']+=1
                        continue
                    if occupied.overlaps(s.start+a,s.end+a):
                        continue
                    words=[_shift(w,start=w.start+a,end=w.end+a) for w in (getattr(s,"words",None) or []) if 0<=w.start<w.end<=length+.001]
                    output.append(_shift(s,start=s.start+a,end=s.end+a,words=words))
                    occupied.add(s.start+a,s.end+a)
                    added=True
                accepted+=int(added)
                if tight and added: stats["tight_retry_accepted"]+=1
            # Agreement on a fragment is not evidence for the whole VAD window.
            # Count residuals separately from candidates that were never decoded.
            from .speech_first import union
            lo,hi=round(target_a*16000),round(target_b*16000)
            covered=union((max(lo,math.floor(x*16000+1e-8)),min(hi,math.ceil(y*16000-1e-8)))
                          for x,y in occupied.visible(target_a,target_b))
            for _, fragments_ in residual_groups([(lo,hi)],covered,minimum):
                for x,y in fragments_:
                    note('unresolved',x/16000,y/16000,'partial_agreement' if added else 'no_agreement')
            if not added and hi-lo<minimum: note('unresolved',target_a,target_b,'no_agreement')
            if progress: progress(attempted,max(budget,.001),f'Kiểm tra khoảng trống: {accepted}/{decoded} ứng viên đạt')
    stats["accepted"]=accepted
    stats['status']='partial' if stats['deferred'] or stats['unresolved'] else 'checked'
    check()
    if progress: progress(max(budget,.001),max(budget,.001),f'Đã kiểm tra {stats["checked"]} · phục hồi {accepted} · hoãn {stats["deferred"]} · nghi vấn {stats["unresolved"]}')
    check()
    return sorted(output,key=lambda s:s.start)


def verify_recovered(segments, original, wav, recognizer, *, cancel=None, progress=None, inference=None, report=None, checkpoint=None, language=None):
    """Keep original segments; admit new gaps only on independent exact text agreement.

    Sherpa is loaded after releasing the primary Whisper model. No timestamp
    changes are made based on Sherpa's VAD-only time estimates.
    """
    import numpy as np
    from contextlib import nullcontext
    from .inference_director import BudgetExhausted
    stats=report if report is not None else {}
    stats.update(calls=0, audio_seconds=0., budget_denied=0, accepted=0, unresolved=0, cache_hits=0, oversized_deferred=0)
    existing={id(s) for s in original}
    from .precision_asr import valid_interval
    added=[]
    for s in segments:
        if id(s) in existing:
            continue
        if not valid_interval(getattr(s,'start',None),getattr(s,'end',None)):
            stats['unresolved']+=1
            continue
        added.append(s)
    out=list(original)
    if cancel is not None and cancel.is_set(): raise InterruptedError('Đã hủy kiểm chứng ASR')
    if not added: return sorted(out,key=lambda s:s.start)
    with wave.open(str(wav),'rb') as f:
        if (f.getframerate(),f.getnchannels(),f.getsampwidth())!=(16000,1,2): raise ValueError('Cần PCM mono 16 kHz')
        duration=f.getnframes()/16000
        for i,s in enumerate(added):
            if cancel is not None and cancel.is_set(): raise InterruptedError('Đã hủy kiểm chứng ASR')
            a=round(s.start*16000); b=round(s.end*16000)
            if not 0<=a<b<=f.getnframes():
                stats['unresolved']+=1
                continue
            f.setpos(a); data=f.readframes(b-a)
            if len(data)!=(b-a)*2: raise ValueError('PCM bị cắt cụt')
            stage=None; key=None
            if checkpoint is not None and isinstance(language,str):
                from .asr_checkpoint import load_stage, save_stage, rows_digest
                from hashlib import sha256
                digest=rows_digest([s],duration)
                if digest is not None:
                    key=sha256(data+repr(('independent-gap-v2',AGREEMENT_POLICY,language,digest,a,b)).encode()).hexdigest()
                    stage='gap-pass-'+key
                    hit=load_stage(checkpoint,stage,duration,upstream=key)
                    if hit and hit[1]==language and rows_digest(hit[0],duration)==digest:
                        if cancel is not None and cancel.is_set(): raise InterruptedError('Đã hủy kiểm chứng ASR')
                        out.append(s); stats['cache_hits']+=1; stats['accepted']+=1
                        if progress: progress(i+1,len(added),'Đối chiếu đoạn phục hồi · checkpoint')
                        continue
            try:
                with inference.attempt('sherpa_gap',(b-a)/16000) if inference is not None else nullcontext():
                    x=np.frombuffer(data,dtype='<i2').astype(np.float32)/32768
                    stats['calls']+=1
                    stats['audio_seconds']+=len(x)/16000
                    st=recognizer.create_stream(); st.accept_waveform(16000,x); recognizer.decode_stream(st)
            except BudgetExhausted:
                stats['budget_denied']+=1
                # An oversized window is not evidence that the entire
                # shared budget is exhausted. Let later shorter windows use it.
                # With a checkpoint, always allow later cache hits as before.
                remaining = inference.remaining_audio() if inference is not None else 0.
                if remaining > 0:
                    stats['oversized_deferred']+=1
                elif checkpoint is None:
                    stats['budget_denied']+=len(added)-i-1
                    break
                continue
            if cancel is not None and cancel.is_set(): raise InterruptedError('Đã hủy kiểm chứng ASR')
            if text_agrees(st.result.text,s.text):
                out.append(s); stats['accepted']+=1
                if stage: save_stage(checkpoint,stage,[s],language,duration,upstream=key)
            else: stats['unresolved']+=1
            if progress: progress(i+1,len(added),'Đối chiếu đoạn phục hồi với Sherpa')
    if cancel is not None and cancel.is_set(): raise InterruptedError('Đã hủy kiểm chứng ASR')
    return sorted(out,key=lambda s:s.start)
