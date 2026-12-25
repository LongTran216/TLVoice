"""Bounded packed recognition for bulk missing-dialogue review only.
Synthetic silence separates source intervals. Never publish a cross-boundary
segment, and never map synthetic silence to source time.
"""
import math
from .speech_first import RATE, check
from .asr_word_evidence import valid_word_evidence

LIMIT_MS = 25000
SEPARATOR_MS = 600
MIN_SEPARATOR_MS = 200
PLAN_PCM_LIMIT = 4 * 1024 * 1024
DECODE_REUSE_LIMIT = 1024 * 1024
DECODE_REUSE_ENTRIES = 8


def edge_silence(audio):
    """Exact digital silence in whole milliseconds at each edge, bounded to 400 ms."""
    import numpy as np
    cap=(SEPARATOR_MS-MIN_SEPARATOR_MS)*16
    def count(x):
        hits=np.flatnonzero(x[:cap])
        return (int(hits[0]) if len(hits) else min(len(x),cap))//16
    return count(audio),count(audio[::-1])


def separator(previous, current):
    return max(MIN_SEPARATOR_MS,SEPARATOR_MS-previous[1]-current[0])


def batches(regions, edges=None):
    batch=[]; size=0
    for a,b in regions:
        gap=separator(edges[batch[-1]],edges[a,b]) if batch and edges is not None else SEPARATOR_MS
        cost=b-a+(gap if batch else 0)
        if batch and size+cost>LIMIT_MS:
            yield batch
            batch=[]; size=0; cost=b-a
        batch.append((a,b)); size+=cost
    if batch: yield batch


def acoustic_priority(audio):
    """Advisory ranking for automatic language detection, not speech classification.

    Prefer variable, in-band evidence. Quiet or tonal audio is never excluded.
    """
    from .acoustic_intelligence import describe
    from .background_intelligence import profile
    energy=describe(audio); spectral=profile(audio)
    return (int(spectral['kind']!='out_of_band'),
            int(energy['kind'] not in ('quiet','clipped','unknown')),
            int(spectral['kind']=='variable_spectrum'),
            spectral['spectral_flux'])


def split_aligned_words(row, mapping):
    """Recover separate region proposals only from complete, confident word evidence.

    Never split a word, invent text, or assign words in synthetic silence.
    A single failed check rejects the entire cross-region hypothesis.
    """
    words=getattr(row,'words',None) or []
    if not words or ''.join(''.join(str(getattr(w,'word','')) for w in words).split())!=''.join(row.text.split()):
        return []
    groups=[]; previous=-1.
    for w in words:
        a,b,p=(getattr(w,k,None) for k in ('start','end','probability'))
        if not all(isinstance(v,(int,float)) and math.isfinite(v) for v in (a,b,p)):
            return []
        if not (row.start<=a<b<=row.end and a>=previous and .60<=p<=1.):
            return []
        if not isinstance(w.word,str) or not w.word.strip(): return []
        hits=[(x,y,u,v) for x,y,u,v in mapping if x/1000<=a<b<=y/1000]
        if len(hits)!=1: return []
        hit=hits[0]
        if groups and groups[-1][0]==hit: groups[-1][1].append(w)
        else: groups.append((hit,[w]))
        previous=b
    if len(groups)<2: return []
    return groups


class PackedGapReview(list):
    def __init__(self,cues,report):
        super().__init__(cues)
        self.packed_report=report


def recognize_packed(model, stream, regions, language, opts, cancel=None, progress=None, folder=None, *, retry=True, budget=None, resume_primary=()):
    import numpy as np
    import hashlib
    import json
    from collections import OrderedDict
    from types import SimpleNamespace
    from time import perf_counter
    from .dialogue_recovery import _pcm, timed_rows
    from .asr_recovery import _shift
    from .asr_checkpoint import load_stage, save_stage, _row
    from .acoustic_intelligence import recovery_view
    from .adaptive_asr import suspicious
    from .precision_asr import word_bounds
    detected=None if language=='auto' else language
    result=[]; pending=[]; done=0
    started=perf_counter(); report=dict(calls=0,cache_hits=0,audio_seconds=0.,primary_calls=0,alternate_calls=0,deferred=0,ranked_packs=0,alternate_preparation_skipped=0,budget_split_packs=0,invalid_word_rows=0)
    primary_attempted=[]; pcm_zero_windows=[]; primary_empty_windows=[]; resumed_windows=[]
    def finish():
        from .deep_gap_recovery import residual_windows
        remaining=residual_windows(regions,result,minimum=100)
        report.update(elapsed_seconds=perf_counter()-started,remaining=len(remaining),remaining_ms=sum(b-a for a,b in remaining),
                      attempt_schema=1,primary_attempted=primary_attempted,pcm_zero_windows=pcm_zero_windows,
                      primary_empty_windows=primary_empty_windows,context_resume_windows=resumed_windows,
                      context_resume_ms=sum(b-a for a,b in resumed_windows))
        return PackedGapReview(sorted(result,key=lambda c:(c.start_ms,c.end_ms)),report)
    unresolved_inputs=set()
    # Structurally valid relative evidence with explicit language is eligible,
    # even if some or all proposals are rejected. Re-run all acceptance gates. Store
    # relative ASR evidence, not source-timed cues, so each hit is mapped again.
    decode_reuse=OrderedDict(); decode_bytes=0
    report.update(exact_empty_decode_hits=0,exact_partial_decode_hits=0,exact_decode_hits=0,exact_decode_audio_seconds_avoided=0.,exact_decode_peak_bytes=0)
    def retain_decode(key, rows, duration, pack_language):
        nonlocal decode_bytes
        if DECODE_REUSE_ENTRIES<=0 or DECODE_REUSE_LIMIT<=0 or key in decode_reuse: return
        try:
            payload=json.dumps([_row(row,duration) for row in rows],ensure_ascii=False,allow_nan=False).encode('utf-8')
        except (TypeError,ValueError,AttributeError,OverflowError):
            return
        if len(payload)>DECODE_REUSE_LIMIT: return
        while decode_reuse and (len(decode_reuse)>=DECODE_REUSE_ENTRIES or decode_bytes+len(payload)>DECODE_REUSE_LIMIT):
            _,old=decode_reuse.popitem(last=False); decode_bytes-=len(old[0])
        decode_reuse[key]=(payload,pack_language); decode_bytes+=len(payload)
        report['exact_decode_peak_bytes']=max(report['exact_decode_peak_bytes'],decode_bytes)

    # Rank only when the actual packed plan exceeds the remaining budget.
    # For explicit languages use bounded centre samples, not full-window FFTs.
    # Reuse accepted individual regions even when adding captions changes the pack.
    # Auto language must still be inferred from the current selection.
    def region_key(a,b):
        return f'gap-region-v2-{a}-{b}'
    def restore(a,b):
        if language=='auto': return []
        cached=load_stage(folder,region_key(a,b),(b-a)/1000)
        if cached is None or cached[1]!=language: return []
        rows=cached[0]
        if any(suspicious(row) for row in rows): return []
        return timed_rows([_shift(row,start=row.start+a/1000,end=row.end+a/1000,words=[]) for row in rows],a,b)
    def remember(a,b,rows):
        if language=='auto': return
        save_stage(folder,region_key(a,b),[_shift(row,start=round(row.start-a/1000,9),end=round(row.end-a/1000,9),words=[]) for row in rows],language,(b-a)/1000)
    remaining=[]; priorities={}; edges={}
    # Retain a bounded prefix of the exact PCM already read for planning.
    # The caller owns an immutable decoded WAV for this task.
    planned_pcm={}; planned_bytes=0
    report.update(plan_pcm_hits=0,plan_pcm_bytes_avoided=0,plan_silence_hits=0,plan_pcm_peak_bytes=0,rank_pcm_hits=0,rank_pcm_bytes_avoided=0,alternate_pcm_hits=0,alternate_pcm_bytes_avoided=0,pack_signal_scans_avoided=0,pack_edge_scans_avoided=0,pack_concat_avoided=0,pack_concat_bytes_avoided=0)
    from .recovery_evidence import evidence_for
    evidence=evidence_for(stream)
    def primary_pcm(a,b):
        raw=planned_pcm.get((a,b))
        if raw is None: return _pcm(stream,a*16,b*16)
        report['plan_pcm_hits']+=1
        report['plan_pcm_bytes_avoided']+=len(raw)
        return np.frombuffer(raw,dtype='<i2').astype(np.float32)/32768
    from .recovery_attempt_evidence import windows
    from .recovery_candidate_gate import signal_cues
    requested=windows(regions); handoff=windows(resume_primary)
    resume_set=set(handoff) if not retry and language!='auto' and requested is not None and handoff is not None and len(handoff)==len(set(handoff)) and set(handoff)<=set(requested) else set()
    for a,b in regions:
        check(cancel)
        cues=signal_cues(stream,restore(a,b),cancel,report)
        if not cues and (a,b) in resume_set:
            # Scheduling evidence, not a cached ASR hypothesis for this new pack.
            primary_attempted.append((a,b)); primary_empty_windows.append((a,b)); resumed_windows.append((a,b)); done+=2; continue
        if cues: result.extend(cues); primary_attempted.append((a,b)); done+=2
        else:
            # Eliminate exact digital silence BEFORE packing: otherwise silent
            # windows consume pack budget and fragment actual recognition work.
            # Read one bounded window at a time; retain only a capped prefix.
            if evidence is not None and evidence.lookup(a*16,b*16) is False:
                report['plan_silence_hits']+=1
                pcm_zero_windows.append((a,b))
                done+=2; continue
            stream.setpos(a*16)
            raw=stream.readframes((b-a)*16)
            if len(raw)!=2*(b-a)*16: raise ValueError('PCM bị cắt cụt.')
            signal = raw.count(b'\0') != len(raw)
            if evidence is not None:
                evidence.remember(a*16,b*16,signal,len(raw))
            if not signal:
                pcm_zero_windows.append((a,b))
                done+=2; continue
            if (a,b) not in planned_pcm and planned_bytes+len(raw)<=PLAN_PCM_LIMIT:
                planned_pcm[a,b]=raw
                planned_bytes+=len(raw)
                report['plan_pcm_peak_bytes']=planned_bytes
            remaining.append((a,b))
            samples=np.frombuffer(raw,dtype='<i2')
            edges[a,b]=edge_silence(samples)
            if detected is None:
                priorities[a,b]=acoustic_priority(samples.astype(np.float32)/32768)
    check(cancel)
    if done and progress: progress(done,2*len(regions),'Đã kiểm tra vùng và đề xuất đã lưu')
    def run(group, alternate=False, prepared=None, prepared_edges=None):
        nonlocal detected
        check(cancel)
        parts=[]; mapping=[]; offset=0; previous=None
        for a,b in group:
            check(cancel)
            audio=prepared[a,b] if prepared is not None else primary_pcm(a,b)
            # The immutable source was checked during planning; alternates
            # were checked after filtering. Reuse their exact edge evidence.
            current=(prepared_edges if prepared is not None else edges)[a,b]
            report['pack_signal_scans_avoided']+=1
            report['pack_edge_scans_avoided']+=1
            if parts:
                gap=separator(previous,current)
                parts.append(np.zeros(gap*16,dtype=np.float32)); offset+=gap
            previous=current
            parts.append(audio); mapping.append((offset,offset+b-a,a,b)); offset+=b-a
        if not mapping: return {}, []
        # An identical deterministic input with no accepted proposal is not a new test.
        # Compare entire packs, including separators and language, not RMS similarity.
        digest=hashlib.sha256()
        for part in parts:
            check(cancel)
            digest.update(memoryview(np.ascontiguousarray(part)))
        input_key=(tuple(mapping),detected,digest.digest())
        def avoid_concat():
            if len(parts)>1:
                report['pack_concat_avoided']+=1
                report['pack_concat_bytes_avoided']+=sum(p.nbytes for p in parts)
        if alternate and input_key in unresolved_inputs:
            avoid_concat()
            return {}, [(a,b) for _,_,a,b in mapping]
        key='gap-pack-v2-'+hashlib.sha256(repr((mapping,alternate,detected,input_key[2].hex(),opts['beam_size'],opts['patience'])).encode()).hexdigest()
        reuse_key=(tuple((x,y) for x,y,_,_ in mapping),detected,input_key[2],opts['beam_size'],opts['patience'])
        eligible=language!='auto' and detected==language
        reused=False
        cached=load_stage(folder,key,offset/1000)
        if cached is not None and (detected is None or cached[1]==detected):
            avoid_concat()
            report["cache_hits"]+=1
            rows,pack_language=cached
        elif eligible and reuse_key in decode_reuse:
            avoid_concat()
            payload,pack_language=decode_reuse[reuse_key]; decode_reuse.move_to_end(reuse_key)
            rows=[SimpleNamespace(**(r|{'words':[SimpleNamespace(**w) for w in r['words']]})) for r in json.loads(payload)]
            reused=True
            report['exact_decode_hits']+=1
            if not rows: report['exact_empty_decode_hits']+=1
            report['exact_decode_audio_seconds_avoided']+=offset/1000
        else:
            if budget is not None and not budget.claim(offset/1000):
                avoid_concat()
                # Try smaller complete windows before deferring a whole pack.
                # Exact cost includes the measured synthetic separators.
                if len(mapping)>1 and any(budget.can_claim((b-a)/1000) for _,_,a,b in mapping):
                    cut=max((i for i,(_,y,_,_) in enumerate(mapping,1) if budget.can_claim(y/1000)),default=1)
                    cut=min(cut,len(mapping)-1)
                    targets=[(a,b) for _,_,a,b in mapping]
                    report['budget_split_packs']+=1
                    left,missing_left=run(targets[:cut],alternate,prepared,prepared_edges)
                    right,missing_right=run(targets[cut:],alternate,prepared,prepared_edges)
                    left.update(right)
                    return left,missing_left+missing_right
                report['deferred']+=len(mapping)
                return {}, []
            report["calls"]+=1; report["audio_seconds"]+=offset/1000
            report["alternate_calls" if alternate else "primary_calls"]+=1
            packed=parts[0] if len(parts)==1 else np.concatenate(parts)
            rows,info=model.transcribe(packed,language=detected,vad_filter=False,
                beam_size=opts['beam_size'],patience=opts['patience'],word_timestamps=True,
                temperature=0.,condition_on_previous_text=False,no_speech_threshold=.6,
                hallucination_silence_threshold=2.)
            fresh=[]
            for row in rows:
                check(cancel); fresh.append(row)
            rows=fresh; check(cancel)
            pack_language=detected or getattr(info,'language',None)
            from .deep_gap_recovery import cacheable_context_rows
            if pack_language and cacheable_context_rows(rows,offset/1000):
                save_stage(folder,key,rows,pack_language,offset/1000)
        from .recovery_attempt_evidence import valid_native_rows
        if not alternate and valid_native_rows(rows,offset/1000):
            primary_attempted.extend((a,b) for _,_,a,b in mapping)
            if not rows and language!='auto' and pack_language==language:
                primary_empty_windows.extend((a,b) for _,_,a,b in mapping)
        grouped={}; ambiguous=set()
        for row in rows:
            check(cancel)
            if not row.text.strip() or not (math.isfinite(row.start) and math.isfinite(row.end) and 0<=row.start<row.end<=offset/1000): continue
            if not valid_word_evidence(row,offset/1000):
                report['invalid_word_rows']+=1
                ambiguous.update((a,b) for x,y,a,b in mapping if row.start*1000<y and row.end*1000>x)
                continue
            lo,hi=word_bounds(row)
            hit=[(x,y,a,b) for x,y,a,b in mapping if lo*1000<y and hi*1000>x]
            if len(hit)>1 and not suspicious(row):
                split=split_aligned_words(row,mapping)
                if split:
                    for (x,y,a,b),words in split:
                        shift=(a-x)/1000
                        grouped.setdefault((a,b),[]).append(_shift(row,start=words[0].start+shift,end=words[-1].end+shift,text=''.join(w.word for w in words).strip(),words=[]))
                    continue
            if len(hit)!=1 or not (hit[0][0]/1000<=lo<hi<=hit[0][1]/1000) or suspicious(row):
                ambiguous.update((a,b) for x,y,a,b in hit); continue
            x,y,a,b=hit[0]; shift=(a-x)/1000
            grouped.setdefault((a,b),[]).append(_shift(row,start=lo+shift,end=hi+shift,words=[]))
        out={}
        for a,b in grouped:
            if (a,b) not in ambiguous:
                native_cues=timed_rows(grouped[a,b],a,b)
                cues=signal_cues(stream,native_cues,cancel,report)
                if cues:
                    out[a,b]=cues
                    if len(cues)==len(native_cues):remember(a,b,grouped[a,b])
        if reused and rows and len(out)<len(mapping):
            report['exact_partial_decode_hits']+=1
        from .deep_gap_recovery import cacheable_context_rows
        if eligible and pack_language==language and cacheable_context_rows(rows,offset/1000) and all(0<=r.start<r.end<=offset/1000 for r in rows):
            retain_decode(reuse_key,rows,offset/1000,pack_language)
        # Empty/rejected packs cannot establish the language for subsequent packs.
        if out and detected is None and isinstance(pack_language,str) and pack_language.strip():
            detected=pack_language
        if not alternate and not out and input_key[1] is not None:
            unresolved_inputs.add(input_key)
        return out,[(a,b) for _,_,a,b in mapping if (a,b) not in out]
    # Prefer a pack with usable acoustic evidence for auto language detection.
    # Preserve temporal order within packs and restore chronological output.
    packs=list(batches(remaining,edges))
    constrained = budget is not None and (
        len(packs)>budget.call_limit-budget.calls or
        sum(sum(b-a for a,b in g)+sum(separator(edges[u],edges[v]) for u,v in zip(g,g[1:])) for g in packs)/1000 > budget.audio_limit-budget.seconds+1e-9)
    if detected is None or constrained:
        if detected is not None:
            for group in packs:
                check(cancel)
                # At most three representative windows per pack.
                for a,b in sorted(group,key=lambda r:(-(r[1]-r[0]),r[0]))[:3]:
                    check(cancel)
                    centre=(a+b)//2
                    lo=max(a,centre-500); hi=min(b,centre+500)
                    raw=planned_pcm.get((a,b))
                    if raw is not None:
                        sample=np.frombuffer(raw,dtype='<i2',count=(hi-lo)*16,offset=(lo-a)*32).astype(np.float32)
                        sample /= 32768
                        report['rank_pcm_hits']+=1
                        report['rank_pcm_bytes_avoided']+=(hi-lo)*32
                    else:
                        sample=_pcm(stream,lo*16,hi*16)
                    priorities[a,b]=acoustic_priority(sample)
        packs.sort(key=lambda g:(max(priorities[r] for r in g if r in priorities),sum(b-a for a,b in g)),reverse=True)
        report['ranked_packs']=len(packs)
    for group in packs:
        found,missing=run(group); result.extend(c for cues in found.values() for c in cues); pending.extend(missing)
        done+=2*len(group)-len(missing)
        if progress: progress(done,2*len(regions),'Nhận dạng vùng nghi thiếu · theo cụm')
    # Retain only unresolved regions from the bounded planning cache.
    pending_keys=set(pending) if retry else set()
    for key in list(planned_pcm):
        if key not in pending_keys: del planned_pcm[key]
    if not retry:
        check(cancel)
        if progress: progress(2*len(regions),2*len(regions),'Hoàn tất lượt nhanh · duyệt lời thoại')
        return finish()
    # Prepare each alternate exactly once, then pack using its measured silence.
    # Keep only one bounded pack and at most one look-ahead window in memory.
    group=[]; prepared={}; prepared_edges={}; size=0; previous=None
    def flush():
        nonlocal done
        if not group: return
        found,_=run(group,True,prepared,prepared_edges)
        result.extend(c for cues in found.values() for c in cues)
        done+=len(group)
        if progress: progress(done,2*len(regions),'Kiểm chứng vùng chưa rõ · theo cụm')
    for a,b in sorted(pending):
        check(cancel)
        # Without a checkpoint directory there is no alternate cache to reuse.
        # Avoid expensive preprocessing after all decode calls are consumed.
        if folder is None and budget is not None and (budget.calls>=budget.call_limit or budget.seconds+(b-a)/1000>budget.audio_limit+1e-9):
            report['deferred']+=1
            report['alternate_preparation_skipped']+=1
            planned_pcm.pop((a,b),None)
            done+=1
            continue
        raw=planned_pcm.pop((a,b),None)
        if raw is None:
            original=_pcm(stream,a*16,b*16)
        else:
            original=np.frombuffer(raw,dtype='<i2').astype(np.float32)
            original /= 32768
            report['alternate_pcm_hits']+=1
            report['alternate_pcm_bytes_avoided']+=len(raw)
        audio,route=recovery_view(original)
        del original, raw
        check(cancel)
        if audio.ndim!=1 or len(audio)!=(b-a)*16 or not np.isfinite(audio).all():
            raise ValueError('Dữ liệu kiểm chứng âm thanh không hợp lệ.')
        if route=='unusable' or not np.any(audio):
            done+=1
            if progress: progress(done,2*len(regions),'Kiểm tra vùng chưa rõ')
            continue
        current=edge_silence(audio)
        gap=separator(previous,current) if group else 0
        if group and size+gap+b-a>LIMIT_MS:
            flush(); group=[]; prepared={}; prepared_edges={}; size=0; gap=0
        group.append((a,b)); prepared[a,b]=audio; prepared_edges[a,b]=current
        size+=gap+b-a; previous=current
    flush()
    check(cancel)
    if progress: progress(2*len(regions),2*len(regions),'Hoàn tất · duyệt lời thoại')
    return finish()
