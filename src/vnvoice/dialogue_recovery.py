"""Timeline-local recognition and independent uncovered-audio evidence (RC240).
All ranges are half-open milliseconds; VAD candidates are not transcript truth.
"""
from pathlib import Path
import math
import tempfile
import wave
from .speech_first import RATE, check, union, transcribe
from .resource_runtime import coordinated_model

PLACEHOLDER = 'Phụ đề mới'


def is_placeholder(cue):
    return cue.text.strip() == PLACEHOLDER and not cue.speaker and not cue.karaoke


def free_ranges(cues, duration, minimum=100):
    if duration<=0: return []
    from .interval_geometry import subtract
    return subtract([(0,duration)], cue_coverage(cues, duration), minimum)


def cue_coverage(cues, duration=None):
    """Genuine cue intervals, clipped to the requested source clock."""
    return [(max(0,c.start_ms), min(duration,c.end_ms) if duration is not None else c.end_ms)
            for c in cues if c.text.strip() and not is_placeholder(c)]


def point_window(cues, point, duration):
    """Never cross an existing genuine cue; include nearby speech around click."""
    if not 0<=point<duration: raise ValueError('Vị trí nằm ngoài video.')
    for a,b in free_ranges(cues,duration,200):
        if a<=point<b:
            if b-a<=8000: return a,b
            lo=max(a,point-1500); hi=min(b,point+6500)
            return max(a,min(lo,hi-200)),hi
    raise ValueError('Vị trí đã có phụ đề. Chọn Nhận dạng lại trên câu đó.')


def split_ranges(ranges, limit=25000, *, minimum=200):
    if limit<400: raise ValueError('Giới hạn vùng quá nhỏ.')
    for a,b in ranges:
        while b-a>limit:
            # Avoid leaving a sub-200 ms tail.
            stop=min(a+limit,b-minimum)
            yield a,stop; a=stop
        if b-a>=minimum: yield a,b


def candidate_windows(cues, regions, duration, pad=200, *, minimum=200):
    """Pad short VAD candidates without touching existing dialogue; merge near gaps."""
    from bisect import bisect_right
    free=free_ranges(cues,duration,minimum); ends=[b for a,b in free]
    padded=[]
    for a,b in union(regions):
        j=bisect_right(ends,a)
        while j<len(free) and free[j][0]<b:
            lo,hi=free[j]; x=max(a,lo); y=min(b,hi)
            if y>x:
                x=max(lo,x-pad); y=min(hi,y+pad)
                if y-x>=minimum: padded.append((x,y))
            j+=1
    return list(split_ranges(union(padded),minimum=minimum))


def gap_review_summary(cues, regions, duration, edge_limit=250):
    """Advisory geometry only: short adjacent gaps may be timing drift, not missing text."""
    from bisect import bisect_left
    boundaries=sorted({t for c in cues if c.text.strip() and not is_placeholder(c)
                       for t in (c.start_ms,c.end_ms) if 0<=t<=duration})
    edge=0
    for a,b in regions:
        if b-a>edge_limit: continue
        i=bisect_left(boundaries,a)
        if (i<len(boundaries) and boundaries[i]==b) or (i<len(boundaries) and boundaries[i]==a):
            edge+=1
    windows=candidate_windows(cues,regions,duration,minimum=100)
    return {'edge':edge,'windows':windows,'seconds':sum(b-a for a,b in windows)/1000}


def adjacent_repeat_candidates(existing, proposals, proximity_ms=350):
    """Flag exact repeated text near an existing cue; not proof of timing drift.

    Repeated speech is possible. Return proposal indices, never delete or retime.
    Index by normalized text and sorted boundaries to avoid quadratic scans.
    """
    from bisect import bisect_left
    from .cue_alignment import normalized
    by_text = {}
    for cue in existing:
        if is_placeholder(cue): continue
        text = normalized(cue.text)
        if not text: continue
        starts, ends = by_text.setdefault(text, ([], []))
        starts.append(cue.start_ms); ends.append(cue.end_ms)
    for starts, ends in by_text.values():
        starts.sort(); ends.sort()
    flagged = set()
    for i, cue in enumerate(proposals):
        pair = by_text.get(normalized(cue.text))
        if pair is None: continue
        starts, ends = pair
        j = bisect_left(starts, cue.end_ms)
        k = bisect_left(ends, cue.start_ms-proximity_ms)
        if ((j<len(starts) and starts[j]-cue.end_ms<=proximity_ms) or
            (k<len(ends) and ends[k]<=cue.start_ms)):
            flagged.add(i)
    return flagged


def _pcm(f,a,b):
    import numpy as np
    f.setpos(a); data=f.readframes(b-a)
    if len(data)!=2*(b-a): raise ValueError('PCM bị cắt cụt.')
    return np.frombuffer(data,dtype='<i2').astype(np.float32)/32768


def scan_gaps_pcm(wav,cues,*,gate=None,cancel=None,progress=None,exclude_spans=()):
    """Sensitive VAD with overlapping windows, confined to uncaptioned audio.
    A second filtered/gain view rescues missed portions, not all decoded media.
    """
    import numpy as np
    from .acoustic_intelligence import recovery_view, quiet_islands
    from .speech_preprocessing import conservative_gain
    if gate is None:
        from faster_whisper.vad import VadOptions,get_speech_timestamps
        def gate(x,threshold):
            opts=VadOptions(threshold=threshold,min_speech_duration_ms=100,
                            min_silence_duration_ms=180,speech_pad_ms=0)
            from .speech_evidence import detect_spans
            return detect_spans(get_speech_timestamps, x, opts, RATE, cancel=cancel)
    found=[]; primary=[]; alternate=[]; routes={}; calls=0; scanned=0; quiet_calls=0; quiet_deferred=0; short_context_calls=0; context_samples=0; covered_skips=0; avoided_pcm_samples=0; pcm_read_samples=0; overlap_pcm_reused=0
    with wave.open(str(wav),'rb') as f:
        if (f.getframerate(),f.getnchannels(),f.getsampwidth())!=(RATE,1,2): raise ValueError('PCM không hợp lệ')
        total=f.getnframes()
        from .video_tools import Cue
        # Already mapped VAD regions need no second search: retain them upstream.
        excluded=[Cue(a*1000//RATE,(b*1000+RATE-1)//RATE,'VAD evidence') for a,b in exclude_spans if 0<=a<b<=total]
        gaps=free_ranges(list(cues)+excluded,total*1000//RATE)
        work=sum(b-a for a,b in gaps); done=0
        for a,b in gaps:
            a*=16; b*=16
            previous_core_evidence=[]
            previous_pcm=None; previous_hi=0
            for core in range(a,b,15*RATE):
                check(cancel); lo=max(a,core-RATE//2); hi=min(b,core+15*RATE+RATE//2)
                found_start=len(found)
                prior=[(max(lo,u),min(hi,v)) for u,v in previous_core_evidence if min(hi,v)>max(lo,u)]
                if prior==[(lo,hi)]:
                    covered_skips+=1; avoided_pcm_samples+=hi-lo
                    x=None; previous_pcm=None
                else:
                    # Keep at most the one-second overlap, not the full prior window.
                    reuse=previous_hi-lo if previous_pcm is not None else 0
                    if 0<reuse<=len(previous_pcm) and previous_hi<hi:
                        fresh=_pcm(f,previous_hi,hi)
                        x=np.concatenate((previous_pcm[-reuse:],fresh))
                        pcm_read_samples+=len(fresh); overlap_pcm_reused+=reuse
                    else:
                        x=_pcm(f,lo,hi); pcm_read_samples+=len(x)
                    scanned+=len(x)
                    previous_pcm=x[-RATE:].copy(); previous_hi=hi
                if x is not None and np.any(x):
                    def detect(view,threshold,offset,cap):
                        nonlocal calls
                        check(cancel); calls+=1
                        return union((offset+max(0,int(u)),offset+min(cap,int(v))) for u,v in gate(view,threshold)
                                     if min(cap,int(v))>max(0,int(u)))
                    # Short boundary gaps need real context for VAD, but only the
                    # uncovered target is eligible for a proposal.
                    if hi-lo<3200:
                        l=max(0,lo-4800); h=min(total,hi+4800)
                        context=_pcm(f,l,h); context_samples+=len(context)
                        short_context=(l,context)
                        first=[(max(lo,u),min(hi,v)) for u,v in detect(context,.35,l,len(context)) if min(hi,v)>max(lo,u)]
                    else:
                        short_context=None
                        first=detect(x,.35,lo,len(x))
                    found.extend(first); primary.extend(first)
                    local_candidates=[]
                    pos=lo
                    # Evidence from the preceding overlapping core remains valid.
                    for u,v in union(first+prior)+[(hi,hi)]:
                        if u-pos>=1600:
                            # Preserve context at gap boundaries; clip returned detections to uncovered part.
                            l=max(lo,pos-3200); h=min(hi,u+3200)
                            # Do not feed isolated 100–199 ms fragments to the
                            # alternate detector: reuse the real context read
                            # for the primary pass. Clip every result below.
                            if not np.any(x[pos-lo:u-lo]):
                                pos=max(pos,v); continue
                            if short_context is not None:
                                l,context=short_context
                                view,route=recovery_view(context)
                            else:
                                view,route=recovery_view(x[l-lo:h-lo])
                            routes[route]=routes.get(route,0)+1
                            if not np.any(view):
                                pos=max(pos,v); continue
                            if short_context is not None: short_context_calls+=1
                            additions=[(max(pos,s),min(u,e)) for s,e in detect(view,.25,l,len(view)) if min(u,e)>max(pos,s)]
                            found.extend(additions); alternate.extend(additions)
                            # A mixed-level gap can hide quiet patches from global gain.
                            remaining=pos
                            for aa,bb in union(additions)+[(u,u)]:
                                if aa-remaining>=3200:
                                    for qa,qb in quiet_islands(x[remaining-lo:aa-lo]):
                                        local_candidates.append((remaining+qa,remaining+qb))
                                remaining=max(remaining,bb)
                        pos=max(pos,v)
                    # Bound extra inference to two patches per 15-second core.
                    ranked=sorted(local_candidates,key=lambda r:(-(r[1]-r[0]),r[0]))
                    quiet_deferred+=max(0,len(ranked)-2)
                    for qa,qb in ranked[:2]:
                        original=x[qa-lo:qb-lo]; boosted=conservative_gain(original)
                        if boosted is original: continue
                        quiet_calls+=1
                        additions=detect(boosted,.25,qa,len(boosted))
                        found.extend(additions); alternate.extend(additions)
                # Only the trailing overlap can intersect the next core.
                next_lo=core+15*RATE-RATE//2
                previous_core_evidence=union((max(next_lo,u),v) for u,v in prior+found[found_start:] if v>next_lo and u<hi)
                done+=min(b,core+15*RATE)-core
                if progress: progress(done,max(1,work*16),'Quét lời thoại chưa có phụ đề · VAD hai lớp')
    return {'schema':1,'sample_rate':RATE,'mode':'gap_scan','duration_seconds':total/RATE,
            'speech_spans':union(found),'primary_vad_spans':union(primary),'alternate_vad_spans':union(alternate),'acoustic_routes':routes,'scanned_samples':scanned,'gap_samples':work*16,'vad_calls':calls,'local_quiet_rescue_calls':quiet_calls,'local_quiet_deferred':quiet_deferred,'short_context_alternate_calls':short_context_calls,'extra_context_samples':context_samples,'covered_core_skips':covered_skips,'avoided_pcm_samples':avoided_pcm_samples,'pcm_read_samples':pcm_read_samples,'overlap_pcm_reused_samples':overlap_pcm_reused}


@coordinated_model
def scan_uncovered_audio(source,cues,checkpoint_dir=None,known_spans_ms=(),known_signature=None,*,progress=None,cancel=None,content_type="dialogue"):
    from .decoded_audio_cache import prepare_audio
    from .media_integrity import source_signature,source_unchanged
    identity=source_signature(source)
    with tempfile.TemporaryDirectory(prefix='vnvoice_gap_scan_') as tmp:
        wav=Path(tmp)/'audio.wav'; decode=prepare_audio(source,wav,checkpoint_dir=checkpoint_dir,cancel=cancel)
        if isinstance(decode,dict) and decode.get('recovered'): raise RuntimeError('Âm thanh AAC lỗi; hãy dùng công cụ Tương thích âm thanh trước khi quét.')
        # Exclude only already-mapped speech from the exact same source. Unknown
        # gaps remain eligible for a fresh scan; the UI retains previous evidence.
        with wave.open(str(wav),'rb') as f:
            frames=f.getnframes()
        known = ()
        if known_signature == identity:
            known = [(a*16,min(b*16,frames)) for a,b in known_spans_ms
                     if type(a) is int and type(b) is int and 0<=a<b and a*16<frames]
        from .music_subtitles import music_content,scan_music_gaps
        if music_content(content_type):
            result=scan_music_gaps(wav,cues,cancel=cancel,progress=progress)
            known=()
        else:
            result=scan_gaps_pcm(wav,cues,cancel=cancel,progress=progress,exclude_spans=known)
        result['reused_evidence_samples']=sum(b-a for a,b in union(known))
    check(cancel)
    if not source_unchanged(source,identity): raise RuntimeError('Nguồn đã thay đổi.')
    return result


def timed_rows(rows,a,b):
    """Keep native ASR timings, reject invalid/overlapping segments rather than invent timings."""
    from .video_tools import Cue
    from .precision_asr import word_bounds
    result=[]
    for row in sorted(rows,key=lambda r:r.start):
        if not row.text.strip() or not (math.isfinite(row.start) and math.isfinite(row.end)): continue
        start,end=word_bounds(row)
        if not (a/1000<=start<end<=b/1000): start,end=row.start,row.end
        lo=round(start*1000); hi=round(end*1000)
        if not a<=lo<hi<=b: continue
        text=row.text.strip()
        if result and result[-1].end_ms>lo:
            if hi<=result[-1].end_ms:
                if text!=result[-1].text: result[-1].text += '\n'+text
                continue
            lo=result[-1].end_ms
        result.append(Cue(lo,hi,text))
    return result


@coordinated_model
def recognize_timeline_regions(source,regions,language,model_size,beam=5,checkpoint_dir=None,*,packed=False,deep=False,verifier="none",progress=None,cancel=None,content_type="dialogue",music_enhance=False,recovery_mode=None,resume_key=None,all_selected=False):
    from time import perf_counter
    started=perf_counter()
    from .decoded_audio_cache import prepare_audio
    from .media_integrity import source_signature,source_unchanged
    from .model_manager import inspect_model
    from .adaptive_asr import policy
    from .region_asr import _LazyRegionModel
    from .music_subtitles import music_content
    music=music_content(content_type)
    from .recovery_policy import POLICIES, RecoveryLedger
    selected=POLICIES[recovery_mode] if recovery_mode is not None else None
    if selected is not None:
        packed=True; deep=selected.deep
        if not selected.independent: verifier='none'
    if music: packed=True
    if music and selected is None: deep=True
    regions=sorted(regions)
    if not regions or any(not 0<=a<b or not (100 if packed else 200)<=b-a<=25000 for a,b in regions) or any(b>c for (a,b),(c,d) in zip(regions,regions[1:])):
        raise ValueError('Vùng nhận dạng phải đủ thời lượng tối thiểu và không chồng lấn (tối đa 25 giây).')
    identity=source_signature(source); info=inspect_model(model_size)
    if not info['ready']: raise RuntimeError('Model Whisper chưa sẵn sàng.')
    opts=policy('manual',model_size,beam); lazy=_LazyRegionModel(info['path'],opts['cpu_threads']); success=False
    result=[]
    try:
        with tempfile.TemporaryDirectory(prefix='vnvoice_timeline_asr_') as tmp:
            wav=Path(tmp)/'audio.wav'; decode_started=perf_counter()
            if progress: progress(0,100,'Chuẩn bị PCM nguồn · nhận dạng vùng nghi thiếu')
            decode=prepare_audio(source,wav,checkpoint_dir=checkpoint_dir,cancel=cancel)
            decode_seconds=perf_counter()-decode_started
            if isinstance(decode,dict) and decode.get('recovered'): raise RuntimeError('Âm thanh AAC lỗi; hãy dùng công cụ Tương thích âm thanh trước khi nhận dạng.')
            with wave.open(str(wav),'rb') as f:
                if (f.getframerate(),f.getnchannels(),f.getsampwidth())!=(RATE,1,2): raise ValueError('PCM không hợp lệ')
                end=f.getnframes()//16
            if music:
                from .music_subtitles import review_music_regions
                from .asr_checkpoint import checkpoint_path,prune_cache
                clipped=[(a,min(b,end)) for a,b in regions if min(b,end)-a>=100]
                folder=checkpoint_path(checkpoint_dir,wav,info['path'],['lyrics-gap-v2',content_type,language,opts],cancel) if checkpoint_dir is not None and clipped else None
                with wave.open(str(wav),'rb') as f:
                    result=review_music_regions(lazy,f,clipped,language,opts,checkpoint=folder,enhance=music_enhance,cancel=cancel,progress=progress,**({"mode":recovery_mode} if selected else {}))
                if folder is not None: prune_cache(checkpoint_dir,folder)
                check(cancel)
                if not source_unchanged(source,identity): raise RuntimeError('Nguồn đã thay đổi.')
                success=True
                return result
            if packed:
                from .gap_batch_asr import recognize_packed
                from .asr_checkpoint import checkpoint_path, prune_cache, AudioFingerprintSession
                fingerprints=AudioFingerprintSession(tmp)
                clipped=[(a,min(b,end)) for a,b in regions if min(b,end)-a>=(100 if packed else 200)]
                folder=checkpoint_path(checkpoint_dir,wav,info['path'],['gap-packed-v2',language,opts],cancel,fingerprints=fingerprints) if checkpoint_dir is not None and clipped else None
                with wave.open(str(wav),'rb') as f:
                    from .recovery_evidence import PCMRecoveryEvidence, SpectralRecoveryEvidence
                    f._vnvoice_recovery_evidence = PCMRecoveryEvidence()
                    f._vnvoice_spectral_evidence = SpectralRecoveryEvidence()
                    f._vnvoice_audio_fingerprints = fingerprints
                    if all_selected and selected is not None:
                        from .selected_gap_recovery import run_selected
                        from .region_model_cache import release
                        def release_model():
                            lazy.close(retain=False)
                            release()
                        from .task_decode_memo import TaskDecodeMemo
                        memo=TaskDecodeMemo(lazy,cancel)
                        result=run_selected(memo,f,clipped,language,opts,recovery_mode,
                            checkpoint=folder,verifier=verifier,checkpoint_root=checkpoint_dir,wav=wav,
                            release_model=release_model,cancel=cancel,progress=progress)
                        result.model_inference_report=memo.report()
                        result.pcm_evidence_report=f._vnvoice_recovery_evidence.report()
                        result.spectral_evidence_report=f._vnvoice_spectral_evidence.report()
                        result.bulk_review_report.update(decode_seconds=decode_seconds,
                            elapsed_seconds=perf_counter()-started,fingerprint=dict(fingerprints.report))
                        result.selection_report['input_regions']=len(regions)
                        result.selection_report['outside_pcm']=sum(1 for a,b in regions if b>end)
                        result.selection_report['outside_pcm_ms']=sum(b-max(a,end) for a,b in regions if b>end)
                        if folder is not None: prune_cache(checkpoint_dir,folder)
                        check(cancel)
                        if not source_unchanged(source,identity): raise RuntimeError('Nguồn đã thay đổi.')
                        success=True
                        return result
                    def packed_progress(done,total,message):
                        if progress: progress(round(65*done/max(1,total)),100,message)
                    ledger=RecoveryLedger(recovery_mode) if selected else None
                    packed_budget=ledger.stage(selected.calls,selected.seconds) if ledger else None
                    # Exact stage handoff applies only to automatic balanced
                    # resume and a validated decoded PCM/model checkpoint.
                    resume_primary=[]
                    resume_root=None; pcm_key=None
                    if recovery_mode=='balanced' and folder is not None and language!='auto':
                        from .context_resume import valid_key,resume_targets
                        if valid_key(resume_key) and valid_key(folder.name):
                            resume_root=Path(checkpoint_dir).parent; pcm_key=folder.name
                            resume_primary=resume_targets(resume_root,resume_key,pcm_key,clipped)
                    result=recognize_packed(lazy,f,clipped,language,opts,cancel,packed_progress if deep else progress,folder,**({"retry":selected.retry and recovery_mode!="balanced","budget":packed_budget} if selected else {}),**({"resume_primary":resume_primary} if resume_primary else {}))
                    if ledger: ledger.commit("packed",packed_budget)
                    packed_report=getattr(result,"packed_report",{})
                    primary_keys={(c.start_ms,c.end_ms,c.text) for c in result}
                    if deep:
                        from .deep_gap_recovery import recover_residual
                        def deep_progress(done,total,message):
                            if progress: progress(65+round((20 if verifier!="none" else 35)*done/max(1,total)),100,message)
                        deep_budget=ledger.stage(selected.calls,selected.seconds) if ledger else None
                        result=recover_residual(lazy,f,clipped,result,language,opts,cancel,deep_progress,**({"checkpoint":folder} if folder is not None else {}),**({"mode":recovery_mode,"budget":deep_budget} if selected else {}),**({"priority_targets":resume_primary} if resume_primary else {}))
                        if ledger: ledger.commit("deep",deep_budget)
                        if verifier != 'none':
                            from .independent_gap_review import independent_review
                            from .region_model_cache import release
                            lazy.close(retain=False)
                            release()
                            def independent_progress(done,total,message):
                                if progress: progress(85+round(15*done/max(1,total)),100,message)
                            independent_budget=ledger.stage(32,120) if ledger else None
                            result=independent_review(f,clipped,result,language,verifier,cancel=cancel,progress=independent_progress,checkpoint_root=checkpoint_dir,wav=wav,**({"budget":independent_budget} if ledger else {}))
                            if ledger: ledger.commit("independent",independent_budget)
                            if progress: progress(100,100,'Hoàn tất kiểm chứng vùng thiếu')
                    if packed_report and hasattr(result,'__dict__'): result.packed_report=packed_report
                    if ledger and hasattr(result,'__dict__'): result.recovery_budget_report=ledger.report()
                    if hasattr(result,'__dict__'):
                        result.pcm_evidence_report=f._vnvoice_recovery_evidence.report()
                        result.spectral_evidence_report=f._vnvoice_spectral_evidence.report()
                        from .recovery_stop import balanced_attempt_complete
                        result.recovery_attempt_complete = balanced_attempt_complete(
                            recovery_mode, clipped, regions, packed_report,
                            getattr(result, 'deep_report', None),
                            getattr(result, 'independent_report', None), verifier=verifier)
                        if recovery_mode=='balanced' and packed_report.get('attempt_schema')==1 and getattr(result,'deep_report',{}).get('attempt_schema')==1:
                            from .recovery_attempt_evidence import balanced_windows
                            result.recovery_attempt_windows=balanced_windows(recovery_mode,clipped,regions,packed_report,result.deep_report,result,verifier=verifier)
                            result.recovery_attempt_complete=result.recovery_attempt_complete and len(result.recovery_attempt_windows)==len(regions)
                        result.bulk_review_report=dict(mode=recovery_mode or 'legacy',decode_seconds=decode_seconds,
                            elapsed_seconds=perf_counter()-started,context_only_retry=recovery_mode=='balanced',
                            fingerprint=dict(fingerprints.report),
                            review_keys=[(c.start_ms,c.end_ms,c.text) for c in result if (c.start_ms,c.end_ms,c.text) not in primary_keys])
                if folder is not None: prune_cache(checkpoint_dir,folder)
                check(cancel)
                if not source_unchanged(source,identity): raise RuntimeError('Nguồn đã thay đổi.')
                if resume_root is not None and hasattr(result,'__dict__'):
                    from .context_resume import update,resume_targets
                    saved=update(resume_root,resume_key,pcm_key,clipped,packed_report,getattr(result,'deep_report',{}),result)
                    next_targets=resume_targets(resume_root,resume_key,pcm_key,clipped) if saved else []
                    result.context_resume_report=dict(saved=saved,resumed=len(resume_primary),resumed_ms=sum(b-a for a,b in resume_primary),
                        deferred=len(next_targets),deferred_ms=sum(b-a for a,b in next_targets))
                success=True
                return result
            from .regional_acoustic_evidence import folder_for, retry_region
            from .asr_checkpoint import prune_cache
            folder = folder_for(checkpoint_dir, wav, info['path'], language, opts, cancel)
            # One file handle and exact adaptive inference checkpoints. A retry
            # returning no text is not a positive acoustic evidence checkpoint.
            with wave.open(str(wav),'rb') as f:
                for i,(a,b) in enumerate(regions):
                    check(cancel); b=min(b,end)
                    if b-a<200:
                        if progress: progress(i+1,len(regions),'Vùng ngoài âm thanh nguồn')
                        continue
                    audio=_pcm(f,a*16,b*16)
                    import numpy as np
                    if np.any(audio):
                        rows,detected=transcribe(lazy,wav,[(a*16,b*16)],language,opts,{},cancel,checkpoint_folder=folder,acoustic_report={},prepared_chunk=audio,cache_empty=False)
                        from .recovery_candidate_gate import signal_cues
                        cues=signal_cues(f,timed_rows(rows,a,b),cancel)
                        if not cues:
                            if progress: progress(i,len(regions),'Vùng chưa ra chữ · thử một lượt giảm nhiễu cục bộ')
                            cues=signal_cues(f,timed_rows(retry_region(folder,lazy,audio,a,b,detected,opts,f.getnframes()/RATE,cancel,retry=retry_empty_region),a,b),cancel)
                        result.extend(cues)
                    if progress: progress(i+1,len(regions),'Nhận dạng cục bộ · giữ timecode từng câu')
            if folder is not None: prune_cache(checkpoint_dir,folder)
        check(cancel)
        if not source_unchanged(source,identity): raise RuntimeError('Nguồn đã thay đổi.')
        success=True
        return result
    finally: lazy.close(retain=success)


def retry_empty_region(model,audio,a,b,language,opts,cancel=None):
    from .acoustic_intelligence import recovery_view, quiet_islands
    from .speech_preprocessing import conservative_gain
    from .asr_recovery import _shift
    check(cancel)
    view,route=recovery_view(audio)
    import numpy as np
    if route=='unusable' or not np.any(view):
        return []
    rows,_=model.transcribe(view, language=None if language=='auto' else language,
        vad_filter=False,beam_size=min(10,max(5,opts['beam_size']+1)),patience=opts['patience'],
        word_timestamps=True,temperature=0.,condition_on_previous_text=False,no_speech_threshold=.8,
        hallucination_silence_threshold=2.)
    result=[]
    for row in rows:
        check(cancel)
        if not (row.text.strip() and math.isfinite(row.start) and math.isfinite(row.end) and 0<=row.start<row.end<=(b-a)/1000+.001): continue
        words=[_shift(w,start=w.start+a/1000,end=w.end+a/1000) for w in getattr(row,'words',[]) or [] if 0<=w.start<w.end<=(b-a)/1000]
        result.append(_shift(row,start=row.start+a/1000,end=min(b/1000,row.end+a/1000),words=words))
    return result


def plan_insertions(cues,approved,locked,duration):
    """Validate every edit before touching the table. Never replace real or locked cues."""
    overlap=lambda x,y: x.start_ms<y.end_ms and y.start_ms<x.end_ms
    remove=set(); insert=[]
    for candidate in sorted(approved,key=lambda c:(c.start_ms,c.end_ms)):
        if not candidate.text.strip() or not 0<=candidate.start_ms<candidate.end_ms<=duration: continue
        hits=[i for i,c in enumerate(cues) if overlap(c,candidate)]
        if any(i in locked or not is_placeholder(cues[i]) for i in hits) or any(overlap(c,candidate) for c in insert): continue
        remove.update(hits); insert.append(candidate)
    return remove,insert
