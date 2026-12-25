"""Streaming signal diagnostics; not a speaker, noise or speech classifier."""
import math
import numpy as np


def inspect_reference(path, *, cancel=None, signal_only=False, pause_scan=False):
    import soundfile as sf
    signature = reference_signature(path)
    def finish(frames, expected):
        if cancel is not None and cancel.is_set(): raise InterruptedError("Đã hủy kiểm tra mẫu giọng")
        if frames != expected: raise ValueError("Mẫu giọng thiếu dữ liệu PCM")
        if not reference_unchanged(path, signature): raise ValueError("Mẫu giọng đã thay đổi khi kiểm tra")
    if signal_only:
        # TTS admission uses only finite samples and peak. Avoid calculating
        # reference-specific histograms, DC, clipping and per-window RMS.
        frames=invalid=0; peak=0.
        quiet_run=leading=internal=0; seen_active=False
        with sf.SoundFile(str(path)) as f:
            expected = len(f)
            if f.samplerate<=0 or f.channels<=0: raise ValueError('Thông số âm thanh không hợp lệ')
            step=max(1,f.samplerate//20)
            blocksize=max(1,65536//step)*step if pause_scan else 65536
            rate=f.samplerate
            for block in f.blocks(blocksize=blocksize,dtype='float32',always_2d=True):
                if cancel is not None and cancel.is_set(): raise InterruptedError('Đã hủy kiểm tra mẫu giọng')
                finite=np.isfinite(block)
                frames+=len(block)
                if finite.all():
                    # Avoid allocating a sanitized copy for ordinary finite PCM.
                    peak=max(peak,float(np.max(np.abs(block))))
                else:
                    invalid+=int(finite.size-np.count_nonzero(finite))
                    peak=max(peak,float(np.max(np.abs(np.where(finite,block,0)))))
                if pause_scan:
                    # 50 ms peak windows, conservative near-silence threshold.
                    # Keep run lengths across block boundaries; no full-file array.
                    for offset in range(0,len(block),step):
                        window=block[offset:offset+step]
                        if np.max(np.abs(window)) < .001:
                            quiet_run += len(window)
                        else:
                            if seen_active: internal=max(internal,quiet_run)
                            else: leading=quiet_run
                            seen_active=True
                            quiet_run=0
        finish(frames, expected)
        if not frames: raise ValueError('Mẫu giọng rỗng')
        result={'invalid_samples':invalid,'peak_dbfs':20*math.log10(max(peak,1e-12))}
        if pause_scan:
            result.update(leading_quiet_seconds=leading/rate if seen_active else 0.,
                          trailing_quiet_seconds=quiet_run/rate if seen_active else 0.,
                          internal_quiet_seconds=internal/rate)
        return result
    frames=clipped=quiet=0; energy=peak=0.; invalid=0
    # Fixed histogram: bounded memory independent of reference length.
    level_hist=np.zeros(121,dtype=np.int64); dc_sum=None
    with sf.SoundFile(str(path)) as f:
        rate=f.samplerate; channels=f.channels; expected=len(f)
        if rate<=0 or channels<=0: raise ValueError('Thông số âm thanh không hợp lệ')
        for block in f.blocks(blocksize=max(1,rate//20),dtype='float32',always_2d=True):
            if cancel is not None and cancel.is_set(): raise InterruptedError('Đã hủy kiểm tra mẫu giọng')
            finite=np.isfinite(block); invalid+=int((~finite).sum())
            x=(block if finite.all() else np.where(finite,block,0)).astype('float64'); n=len(x)
            squared=x*x; magnitude=np.abs(x)
            frames+=n; energy+=float(np.sum(squared)); peak=max(peak,float(np.max(magnitude)))
            rms_block=float(np.sqrt(np.mean(squared)))
            db=max(-120.,min(0.,20*math.log10(max(rms_block,1e-12))))
            level_hist[int(round(db))+120]+=n
            block_sum=np.sum(x,axis=0)
            dc_sum=block_sum if dc_sum is None else dc_sum+block_sum
            clipped+=int((magnitude>=.999).sum())
            if rms_block<.003: quiet+=n
    finish(frames, expected)
    if not frames: raise ValueError('Mẫu giọng rỗng')
    duration=frames/rate; rms=math.sqrt(energy/(frames*channels)); clip=clipped/(frames*channels); silence=quiet/frames
    warnings=[]
    dc_offset=float(np.max(np.abs(dc_sum/frames)))
    cumulative=np.cumsum(level_hist)
    p10=int(np.searchsorted(cumulative,.1*frames))-120
    p90=int(np.searchsorted(cumulative,.9*frames))-120
    if dc_offset>.02: warnings.append('Tín hiệu có độ lệch DC đáng kể; cần kiểm tra bản ghi')
    if not 3<=duration<=8: warnings.append('Nên thử mẫu 3–8 giây')
    if rate<16000: warnings.append('Tần số lấy mẫu thấp hơn 16 kHz')
    if rms<.01: warnings.append('Tín hiệu rất nhỏ hoặc gần im lặng')
    if clip>.001: warnings.append('Có nhiều mẫu tín hiệu gần mức clipping')
    if silence>.35: warnings.append('Nhiều khoảng tín hiệu rất nhỏ')
    if invalid: warnings.append('Có mẫu tín hiệu không hữu hạn')
    return dict(duration=duration,rate=rate,channels=channels,rms_dbfs=20*math.log10(max(rms,1e-12)),peak_dbfs=20*math.log10(max(peak,1e-12)),near_clip_fraction=clip,quiet_fraction=silence,invalid_samples=invalid,dc_offset=dc_offset,block_p10_dbfs=p10,block_p90_dbfs=p90,warnings=warnings)


def inspect_reference_deep(path, *, transcript='', language='auto', model_size='small', check_speakers=False, recognize=False, cancel=None, progress=None):
    """Opt-in local model evidence, not a guarantee of speaker identity or fidelity."""
    signature = reference_signature(path)
    result = inspect_reference(path, cancel=cancel)
    if result['duration'] > 30:
        raise ValueError('Kiểm chứng sâu chỉ hỗ trợ mẫu tối đa 30 giây; hãy chọn đoạn ngắn.')
    def check():
        if cancel is not None and cancel.is_set(): raise InterruptedError('Đã hủy kiểm chứng mẫu giọng')
        if not reference_unchanged(path, signature): raise ValueError('Mẫu giọng đã thay đổi khi kiểm chứng')
    check()
    if transcript.strip() or recognize:
        from .subtitle_ai import transcribe_video
        from .model_manager import inspect_model
        from .cue_alignment import normalized
        from .subtitle_benchmark import edit_distance
        if not inspect_model(model_size)['ready']: raise RuntimeError('Cần cài Whisper cục bộ trước khi kiểm chứng transcript')
        if progress: progress(20,100,'Kiểm chứng transcript')
        cues = transcribe_video(str(path), language, model_size, gap_recovery=False, cancel=cancel)
        recognized = ' '.join(c.text for c in cues)
        result['recognized'] = recognized
        if transcript.strip():
            expected = normalized(transcript)
            if not expected: raise ValueError('Transcript mẫu không có nội dung nhận dạng được')
            cer = edit_distance(expected, normalized(recognized))/len(expected)
            result['transcript_cer'] = cer
            if cer > .2: result['warnings'].append('Transcript ASR khác mẫu khai báo; cần nghe lại (ASR cũng có thể sai).')
    check()
    if check_speakers:
        from .speaker_diarization import diarize_video
        from .video_tools import Cue
        if progress: progress(55,100,'Kiểm chứng số người nói')
        turns = diarize_video(str(path), backend='sherpa_onnx', cues=[Cue(0,round(result['duration']*1000),'reference')], cancel=cancel)
        # Count only labels with at least 500 ms union support; avoid treating short noise as speakers.
        from .speaker_quality import _union_duration
        grouped = {}
        for t in turns:
            a,b=max(0,t.start_ms),min(round(result['duration']*1000),t.end_ms)
            if b>a and str(t.speaker).strip() not in ('','Chưa rõ'):
                grouped.setdefault(t.speaker,[]).append((a,b))
        labels = [k for k,v in grouped.items() if _union_duration(v)>=500]
        result['speaker_candidates'] = len(labels)
        if len(labels)!=1: result['warnings'].append('Phân vai mẫu không xác nhận được một người nói duy nhất; cần nghe lại.')
    check()
    if progress: progress(99,100,'Hoàn tất kiểm chứng mẫu')
    return result


def reference_signature(path):
    from pathlib import Path
    p = Path(path).resolve(strict=True)
    stat = p.stat()
    return str(p), stat.st_size, stat.st_mtime_ns, stat.st_dev, stat.st_ino, stat.st_ctime_ns


def _active_windows(x, step, check):
    """Find first/last active windows using bounded batches, including partial tail."""
    first = last = None
    complete = len(x) // step
    # Keep scratch memory bounded even for high-rate multichannel references.
    batch = max(1, min(128, 262144 // (step * x.shape[1])))
    for i in range(0, complete, batch):
        check()
        end = min(complete, i + batch)
        windows = x[i*step:end*step].reshape(end-i, step, x.shape[1])
        levels = np.sqrt(np.mean(windows**2, axis=(1,2)))
        hits = np.flatnonzero(levels >= .003)
        if hits.size:
            if first is None: first = (i + int(hits[0])) * step
            last = (i + int(hits[-1])) * step
    if complete*step < len(x):
        check()
        if np.sqrt(np.mean(x[complete*step:]**2)) >= .003:
            if first is None: first = complete*step
            last = complete*step
    check()
    return first, last


def prepare_reference(path, output, *, cancel=None):
    """Bounded, conservative trim and gain. Publish a new WAV, never replace a source."""
    from pathlib import Path
    import soundfile as sf
    import tempfile, shutil
    source = Path(path).resolve(strict=True); target = Path(output)
    signature = reference_signature(source)
    if source == target.resolve(): raise ValueError('Không ghi đè mẫu nguồn')
    if target.suffix.lower() != '.wav': raise ValueError('Đầu ra phải là WAV')
    if target.exists(): raise FileExistsError(str(target))
    def check():
        if cancel is not None and cancel.is_set(): raise InterruptedError('Đã hủy chuẩn hóa mẫu')
        if not reference_unchanged(source, signature): raise ValueError('Mẫu giọng đã thay đổi khi chuẩn hóa')
    check()
    with sf.SoundFile(str(source)) as f:
        rate = f.samplerate
        if not 1 <= f.channels <= 8 or not 8000 <= rate <= 192000 or not 0 < len(f) <= 30*rate:
            raise ValueError('Chọn mẫu âm thanh hợp lệ, tối đa 30 giây')
        expected = len(f)
        x = f.read(dtype='float32', always_2d=True)
        if len(x) != expected: raise ValueError('Mẫu giọng thiếu dữ liệu PCM')
    check()
    if not np.isfinite(x).all(): raise ValueError('Mẫu có dữ liệu không hợp lệ')
    step = max(1, rate//50)
    first, last = _active_windows(x, step, check)
    if first is None: raise ValueError('Không phát hiện đủ tín hiệu để chuẩn hóa')
    pad = round(.12*rate)
    a = max(0,first-pad); b = min(len(x),last+step+pad)
    # Preserve short/quiet speech onsets: trim only clearly quiet edges, not internal pauses.
    y = x[a:b].copy(); peak = float(np.max(np.abs(y)))
    if peak < .003: raise ValueError('Tín hiệu quá nhỏ')
    rms = float(np.sqrt(np.mean(y**2)))
    gain = min(3., .89/peak, max(1., .125/max(rms,1e-9)))
    y *= gain
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.voice-prep-',dir=target.parent) as td:
        staged = Path(td)/'sample.wav'
        sf.write(str(staged),y,rate,subtype='PCM_16')
        result = inspect_reference(staged,cancel=cancel)
        check()
        # Exclusive creation prevents a concurrent job from overwriting another output.
        with target.open('xb') as dst:
            try:
                with staged.open('rb') as src: shutil.copyfileobj(src,dst)
                dst.flush()
                check()
            except BaseException:
                dst.close(); target.unlink(missing_ok=True); raise
    return dict(path=str(target),quality=result,trim_start_ms=round(a*1000/rate),trim_end_ms=round((len(x)-b)*1000/rate),gain=gain)


def reference_unchanged(path, signature):
    try:
        return reference_signature(path) == signature
    except OSError:
        return False
