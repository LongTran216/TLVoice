"""Speech-first planner: absolute PCM sample coordinates, bounded memory, no cut WAVs."""
import math
import wave
from .asr_recovery import _shift

RATE = 16000


def check(cancel):
    if cancel is not None and cancel.is_set():
        raise InterruptedError('Đã hủy Speech-First')


from .interval_geometry import union


def scan(wav, options, cancel=None, progress=None, gate=None, *, acoustic_report=None, rescue_gate=None):
    """Scan overlapping 60s windows; retain all detections, not just central ones."""
    import numpy as np
    import os
    builtin_gate = gate is None
    if gate is None:
        from faster_whisper.vad import get_speech_timestamps, VadOptions
        config = VadOptions(**(dict(options) | {"speech_pad_ms": 0}))
        def gate(x):
            from .speech_evidence import detect_spans
            return detect_spans(get_speech_timestamps, x, config, RATE, cancel=cancel)
    builtin_rescue_gate = rescue_gate is None and os.environ.get("VNVOICE_DISABLE_VAD_CACHE") != "1"
    if acoustic_report is not None and rescue_gate is None:
        from faster_whisper.vad import get_speech_timestamps, VadOptions
        def rescue_gate(x, threshold):
            cfg=VadOptions(**(dict(options) | {"speech_pad_ms":0,"threshold":threshold,"min_speech_duration_ms":min(100,options.get("min_speech_duration_ms",180)),"min_silence_duration_ms":min(180,options.get("min_silence_duration_ms",450))}))
            from .speech_evidence import detect_spans
            return detect_spans(get_speech_timestamps, x, cfg, RATE, cancel=cancel)
    spans = []
    with wave.open(str(wav), 'rb') as f:
        if (f.getframerate(), f.getnchannels(), f.getsampwidth()) != (RATE, 1, 2):
            raise ValueError('Speech-First cần PCM mono 16 kHz')
        total = f.getnframes()
        for core in range(0, total, 60*RATE):
            check(cancel)
            a, b = max(0, core-2*RATE), min(total, core+62*RATE)
            f.setpos(a)
            data=f.readframes(b-a)
            if len(data)!=(b-a)*2: raise ValueError('PCM VAD bị cắt cụt')
            # Only skip exact digital zero, never quiet speech or merely low RMS.
            if builtin_gate and data.count(b'\0')==len(data):
                if acoustic_report is not None:
                    acoustic_report['vad_zero_windows']=acoustic_report.get('vad_zero_windows',0)+1
                    acoustic_report['vad_zero_samples']=acoustic_report.get('vad_zero_samples',0)+b-a
                if progress: progress(min(total, core+60*RATE),max(1,total),'Speech-First: bỏ qua PCM bằng 0')
                continue
            x = np.frombuffer(data, dtype='<i2').astype(np.float32)/32768
            local=[(max(0,int(lo)),min(len(x),int(hi))) for lo,hi in gate(x) if min(len(x),int(hi))>max(0,int(lo))]
            if acoustic_report is not None:
                from .acoustic_intelligence import rescue_regions
                extra,calls=rescue_regions(x,local,options.get("threshold",.5),rescue_gate,cancel,background_report=acoustic_report, reuse_exact=builtin_rescue_gate)
                local.extend(extra)
                acoustic_report["vad_rescue_calls"]=acoustic_report.get("vad_rescue_calls",0)+calls
                acoustic_report["vad_rescue_samples"]=acoustic_report.get("vad_rescue_samples",0)+sum(b-a for a,b in extra)
            for lo, hi in local:
                lo, hi = max(0, int(lo)), min(len(x), int(hi))
                if hi > lo:
                    spans.append((a+lo, a+hi))
            if progress: progress(min(total, core+60*RATE), max(1,total), 'Speech-First: lập bản đồ lời nói')
    return union(spans), total


def plan(spans, total, *, limit=25*RATE, gap=2*RATE, pad=RATE//4, boundaries=()):
    """Group nearby turns, retaining original silence. Disjoint windows avoid duplicated text.
    Continuous regions exceeding limit are cut at a hard boundary, not a semantic sentence.
    """
    groups = []
    for a,b in union((max(0,a-pad), min(total,b+pad)) for a,b in spans):
        if groups and a-groups[-1][1] <= gap and b-groups[-1][0] <= limit:
            groups[-1] = (groups[-1][0], b)
        else:
            groups.append((a,b))
    result=[]
    from bisect import bisect_right
    boundaries=sorted(boundaries)
    for a,b in groups:
        while b-a > limit:
            # Prefer a known safe turn boundary near the limit; never cut at
            # an ambiguous/overlapping speaker change.
            j=bisect_right(boundaries,a+limit)-1
            cut=boundaries[j] if j>=0 and boundaries[j]>=a+limit*0.6 else a+limit
            result.append((a,cut)); a = cut
        if b>a: result.append((a,b))
    return result


def _checked_words(row, lo, hi):
    """Keep segment text, but discard contradictory native word evidence."""
    from .asr_word_evidence import valid_word_evidence
    if not valid_word_evidence(row, hi):
        return []
    words = list(getattr(row, "words", None) or [])
    return words if all(lo <= w.start < w.end <= hi for w in words) else []


def transcribe(model, wav, chunks, language, opts, hints, cancel=None, progress=None, checkpoint_folder=None, *, acoustic_report=None, prepared_chunk=None, chunk_callback=None, skip_exact_silence=False, silence_core_bounds=None, review_stats=None, cache_empty=True, strict_words=False):
    """Decode independent PCM windows; callback mode streams rows instead of accumulating them."""
    import numpy as np
    from .asr_word_evidence import finite_number, valid_word_evidence
    from .asr_checkpoint import load_stage, save_stage
    from .cache_telemetry import record
    from time import perf_counter
    # Reuse the exact private PCM region already read by the caller.
    if prepared_chunk is not None:
        if len(chunks)!=1 or not isinstance(prepared_chunk,np.ndarray) or prepared_chunk.dtype!=np.float32 or prepared_chunk.shape!=(chunks[0][1]-chunks[0][0],):
            raise ValueError('PCM vùng chuẩn bị không hợp lệ')
    raw=[]; detected=None if language=='auto' else language
    with wave.open(str(wav),'rb') as f:
        if (f.getframerate(), f.getnchannels(), f.getsampwidth()) != (RATE, 1, 2):
            raise ValueError("Speech-First cần PCM mono 16 kHz")
        if any(not 0<=a<b<=f.getnframes() for a,b in chunks):
            raise ValueError("PCM vùng ngoài nguồn")
        total=sum(b-a for a,b in chunks); done=0
        duration=f.getnframes()/RATE
        # Auto language detection on the longest available chunk, not a brief interjection.
        ordered=sorted(chunks,key=lambda c:-(c[1]-c[0])) if detected is None else chunks
        for a,b in ordered:
            check(cancel)
            stage=f'speech-{a}-{b}'
            # A lexical checkpoint from a normal review must not override
            # the conservative exact-silence policy of a later review.
            audio = None
            left,right = (silence_core_bounds or {}).get((a,b),(a,b))
            if not a<=left<right<=b:
                raise ValueError('Biên kiểm chứng PCM không hợp lệ')
            def core_is_silent(samples):
                return not np.any(samples[left-a:right-a])
            cached=load_stage(checkpoint_folder,stage,duration)
            if skip_exact_silence and cached is not None:
                if prepared_chunk is not None:
                    if not 0<=a<b<=f.getnframes(): raise ValueError('PCM vùng ngoài nguồn')
                    audio=prepared_chunk.copy()
                    if acoustic_report is not None: acoustic_report['prepared_chunk_hits']=acoustic_report.get('prepared_chunk_hits',0)+1
                else:
                    f.setpos(a)
                    data=f.readframes(b-a)
                    if len(data)!=(b-a)*2: raise ValueError('PCM ASR bị cắt cụt')
                    audio=np.frombuffer(data,dtype='<i2').astype(np.float32)/32768
                if core_is_silent(audio):
                    cached=None
            if cached is not None:
                saved,lang=cached
                if lang and (saved or cache_empty) and (detected is None or lang==detected) and all(a/RATE<=r.start<r.end<=b/RATE for r in saved):
                    invalid_saved=strict_words and any(not valid_word_evidence(r,b/RATE) or
                        any(not a/RATE<=w.start<w.end<=b/RATE for w in (getattr(r,'words',None) or ())) for r in saved)
                    if not invalid_saved:
                        saved = [_shift(r, words=_checked_words(r, a/RATE, b/RATE)) for r in saved]
                        if review_stats is not None: review_stats['cached']=review_stats.get('cached',0)+1
                        record("speech_chunks", "hit")
                        detected=lang; done+=b-a
                        if chunk_callback is None: raw.extend(saved)
                        if acoustic_report is not None: acoustic_report["cached_chunks"]=acoustic_report.get("cached_chunks",0)+1
                        if chunk_callback is not None: chunk_callback(a,b,saved)
                        if progress: progress(done,max(1,total),'Speech-First: tiếp tục từ checkpoint cụm')
                        continue
            if audio is not None:
                pass  # PCM already checked against the cached lexical evidence.
            elif prepared_chunk is not None:
                if not 0<=a<b<=f.getnframes(): raise ValueError('PCM vùng ngoài nguồn')
                audio=prepared_chunk.copy()  # protect retry evidence from model mutations
                if acoustic_report is not None: acoustic_report['prepared_chunk_hits']=acoustic_report.get('prepared_chunk_hits',0)+1
            else:
                f.setpos(a)
                data=f.readframes(b-a)
                if len(data)!=(b-a)*2: raise ValueError('PCM ASR bị cắt cụt')
                audio=np.frombuffer(data,dtype='<i2').astype(np.float32)/32768
            # Optional conservative review shortcut: no lexical evidence can
            # originate from an entirely zero target PCM interval. Keep it unknown,
            # do not create a synthetic inference checkpoint or detect language.
            if skip_exact_silence and core_is_silent(audio):
                check(cancel)
                done+=b-a
                if acoustic_report is not None:
                    acoustic_report["exact_silence_skipped_chunks"]=acoustic_report.get("exact_silence_skipped_chunks",0)+1
                    acoustic_report["exact_silence_skipped_samples"]=acoustic_report.get("exact_silence_skipped_samples",0)+b-a
                if review_stats is not None: review_stats['silent']=review_stats.get('silent',0)+1
                if chunk_callback is not None: chunk_callback(a,b,[])
                if progress: progress(done,max(1,total),'Speech-First: vùng PCM bằng 0; chưa đủ bằng chứng')
                continue
            beam=opts["beam_size"]
            if acoustic_report is not None:
                from .acoustic_intelligence import describe, regional_beam
                evidence=describe(audio); beam=regional_beam(beam,evidence)
                if evidence["kind"]=="quiet":
                    from .speech_preprocessing import conservative_gain
                    enhanced=conservative_gain(audio)
                    if enhanced is not audio:
                        audio=enhanced
                        acoustic_report["quiet_gain_chunks"]=acoustic_report.get("quiet_gain_chunks",0)+1
                counts=acoustic_report.setdefault("chunk_classes",{})
                kind=evidence["kind"]; counts[kind]=counts.get(kind,0)+1
                beams=acoustic_report.setdefault("beam_counts",{}); key=str(beam); beams[key]=beams.get(key,0)+1
            if acoustic_report is not None and progress:
                progress(done,max(1,total),f'Speech-First: cụm {a/RATE:.2f}–{b/RATE:.2f}s · Beam {beam}')
            started=perf_counter()
            record("speech_chunks", "miss" if checkpoint_folder is not None else "bypass")
            if review_stats is not None: review_stats['inferred']=review_stats.get('inferred',0)+1
            rows,info=model.transcribe(audio, language=detected, vad_filter=False,
                beam_size=beam, patience=opts['patience'], word_timestamps=True,
                temperature=0., condition_on_previous_text=False, hallucination_silence_threshold=2.0, **hints)
            if detected is None: detected=info.language
            chunk_rows=[]; invalid_view=False
            for s in rows:
                check(cancel)
                if not isinstance(getattr(s,'text',None),str):
                    if strict_words:invalid_view=True
                    continue
                if not s.text.strip():continue
                if not (finite_number(getattr(s,'start',None)) and finite_number(getattr(s,'end',None)) and 0<=s.start<s.end<=len(audio)/RATE+.001 and s.start<len(audio)/RATE):
                    if strict_words: invalid_view=True
                    continue
                words=_checked_words(s, 0, len(audio)/RATE)
                if strict_words:
                    if not valid_word_evidence(s,len(audio)/RATE) or (getattr(s,'words',None) and not words):
                        invalid_view=True
                        continue
                chunk_rows.append(_shift(s,start=s.start+a/RATE,end=min(b/RATE,s.end+a/RATE),words=[_shift(w,start=w.start+a/RATE,end=min(b/RATE,w.end+a/RATE)) for w in words]))
            check(cancel)
            if invalid_view:
                chunk_rows=[]
                if review_stats is not None:review_stats['invalid_views']=review_stats.get('invalid_views',0)+1
            if acoustic_report is not None:
                acoustic_report["speech_chunk_inference_calls"]=acoustic_report.get("speech_chunk_inference_calls",0)+1
                acoustic_report["speech_chunk_inference_seconds"]=acoustic_report.get("speech_chunk_inference_seconds",0.)+perf_counter()-started
            if chunk_callback is None: raw.extend(chunk_rows)
            if detected and (chunk_rows or cache_empty): save_stage(checkpoint_folder,stage,chunk_rows,detected,duration)
            done+=b-a
            if chunk_callback is not None: chunk_callback(a,b,chunk_rows)
            if progress: progress(done,max(1,total),'Speech-First: nhận dạng cụm ngữ cảnh')
    return sorted(raw,key=lambda s:s.start), detected or 'auto'


def uncovered(spans, rows, minimum=RATE//5):
    """Return uncovered VAD intervals, not proof of missing words."""
    from .precision_asr import valid_interval
    covered=union((round(s.start*RATE),round(s.end*RATE)) for s in rows if getattr(s,'text','').strip() and valid_interval(s.start,s.end))
    return subtract_coverage(spans, covered, minimum)

def subtract_coverage(spans, covered, minimum):
    """Uncovered half-open ranges; shared by point and speech-first recovery."""
    from .interval_geometry import subtract
    return subtract(spans, covered, minimum)


def speaker_evidence(turns, total):
    """Sherpa turns provide supplementary speech evidence, not transcript truth."""
    valid=sorted((max(0,t.start_ms*16),min(total,t.end_ms*16),t.speaker) for t in turns if 0<=t.start_ms<t.end_ms and t.start_ms*16<total)
    spans=union((a,b) for a,b,_ in valid)
    # A boundary is eligible only in a gap between disjoint turns.
    cuts=[]; end=0; last=None
    for a,b,label in valid:
        if last is not None and label!=last and a-end>=RATE//10:
            cuts.append((a+end)//2)
        if b>end: end=b; last=label
    return spans,cuts
