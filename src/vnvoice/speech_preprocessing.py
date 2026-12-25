"""Optional speech-band filtering for analysis only, not source separation."""
import os


def speech_filter_args(*, preserve_timeline=False):
    mode=os.environ.get('VNVOICE_SPEECH_FILTER','off').strip().lower()
    if mode not in ('off','bandpass'):
        raise ValueError('VNVOICE_SPEECH_FILTER phải là off hoặc bandpass')
    filters = ['aresample=16000:async=1:first_pts=0'] if preserve_timeline else []
    if mode=='bandpass': filters += ['highpass=f=70','lowpass=f=6000']
    return ['-af',','.join(filters)] if filters else []


def conservative_gain(samples):
    """Only boost quiet PCM; no filtering, no clipping, no timebase changes.

    This is signal-level normalization, not speech isolation or noise reduction.
    """
    import numpy as np
    x = np.asarray(samples, dtype=np.float32)
    if not x.size or not np.isfinite(x).all(): return x
    peak = float(np.max(np.abs(x)))
    if peak < .002 or peak >= .20: return x
    gain = min(3., .20/peak)
    return x * gain


ASR_FILTERS = {
    'off': '',
    'speech_band': 'highpass=f=75,lowpass=f=6500',
    'noise_light': 'highpass=f=75,lowpass=f=6500,apad=pad_len=400,afftdn=nr=6:nf=-45:tn=1,atrim=start_sample=400,asetpts=PTS-STARTPTS',
}


def enhance_asr_pcm(source, target, mode, cancel=None):
    """Filter a private ASR copy, retaining exactly the original sample count.

    Never change the shared decoded PCM or the original media. No source separation.
    """
    import subprocess
    import tempfile
    import wave
    from pathlib import Path
    from .runtime_diagnostics import require_executable
    if mode not in ASR_FILTERS or mode == 'off':
        raise ValueError('Chế độ lọc ASR không hợp lệ')
    source, target = Path(source), Path(target)
    if source.resolve() == target.resolve():
        raise ValueError('Không ghi đè PCM nguồn')
    def check():
        if cancel is not None and cancel.is_set():
            raise InterruptedError('Đã hủy lọc âm thanh ASR')
    def frames(path):
        with wave.open(str(path), 'rb') as w:
            if (w.getnchannels(), w.getsampwidth(), w.getframerate()) != (1, 2, 16000):
                raise ValueError('PCM ASR không hợp lệ')
            n = w.getnframes()
            if not n: raise ValueError('PCM rỗng')
            w.setpos(n-1)
            if len(w.readframes(1)) != 2: raise ValueError('PCM bị cắt cụt')
            return n
    check()
    count = frames(source)
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        out = Path(tmp)/'filtered.wav'
        filters = ASR_FILTERS[mode]
        args = [require_executable('ffmpeg'), '-nostdin', '-hide_banner', '-loglevel', 'error', '-xerror', '-y', '-filter_threads', '1', '-i', str(source), '-af', filters, '-c:a', 'pcm_s16le', '-ar', '16000', '-ac', '1', str(out)]
        with tempfile.TemporaryFile() as log:
            proc = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=log, creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            try:
                while True:
                    check()
                    try: code = proc.wait(timeout=.15); break
                    except subprocess.TimeoutExpired: continue
                if code:
                    log.seek(0); raise RuntimeError('Không thể lọc ASR: '+log.read(2048).decode('utf-8','replace'))
            finally:
                if proc.poll() is None: proc.kill(); proc.wait()
        check()
        if frames(out) != count: raise RuntimeError('Lọc ASR làm thay đổi số mẫu; không sử dụng kết quả')
        os.replace(out, target)
    return target
