"""Cancellable audio preparation and monotonic phase progress for offline ASR."""
import math
import os
import subprocess
import tempfile

from .runtime_diagnostics import require_executable
from .media_decode_diagnostics import inspect_log, reject_incomplete_source, aac_recovery_allowed, OUTPUT_FAILURE_MARKERS

def phase_progress(callback, start, end, *, measured=False):
    if callback is None:
        return None
    last = start
    estimator = None
    if measured:
        from .progress_events import PhaseRateEstimator
        estimator = PhaseRateEstimator()
    def report(done, total, stage):
        nonlocal last
        if not math.isfinite(done) or not math.isfinite(total) or total <= 0:
            return
        last = max(last, start + round((end-start)*max(0, min(1, done/total))))
        callback(last, 1000, estimator.label(done, total, stage) if estimator else stage)
    return report

def extract_audio(source, target, cancel=None):
    """Decode strictly first; retry known AAC corruption with timestamp-aware resampling.

    Return diagnostics to callers. Never replace an existing output on failure.
    """
    import wave
    import logging
    from pathlib import Path
    from .resource_runtime import cpu_budget
    def check():
        if cancel is not None and cancel.is_set():
            raise InterruptedError('Đã hủy trích xuất âm thanh')
    check()
    source, target = Path(source), Path(target)
    from .media_integrity import ensure_distinct_audio_target
    from .decoded_audio_cache import source_signature, source_unchanged
    ensure_distinct_audio_target(source, target)
    signature = source_signature(source)
    target.parent.mkdir(parents=True, exist_ok=True)
    flags = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
    exe = require_executable('ffmpeg')
    def attempt(temp, recovery):
        options = ['-fflags', '+discardcorrupt', '-err_detect', 'ignore_err'] if recovery else ['-xerror']
        args = [exe, '-nostdin', '-hide_banner', '-loglevel', 'error', '-y',
                '-threads', str(cpu_budget(2)), '-filter_threads', '1', *options, '-vn', '-sn', '-dn', '-i', str(source),
                '-map', '0:a:0', '-vn', '-sn', '-dn', '-ac', '1', '-ar', '16000',
                '-af', 'aresample=16000:async=1:first_pts=0',
                '-c:a', 'pcm_s16le', '-f', 'wav', str(temp)]
        with tempfile.TemporaryFile() as log:
            proc = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=log, creationflags=flags)
            try:
                while True:
                    check()
                    try:
                        code = proc.wait(timeout=.15)
                        break
                    except subprocess.TimeoutExpired:
                        continue
                diagnostic = inspect_log(log, check)
                return code, diagnostic
            finally:
                if proc.poll() is None:
                    proc.kill()
                    proc.wait()
    with tempfile.TemporaryDirectory(prefix='vnvoice_decode_', dir=target.parent) as folder:
        temp = Path(folder)/'audio.wav'
        code, diagnostic = attempt(temp, False)
        reject_incomplete_source(diagnostic)
        recovered = False
        if code or diagnostic.strip():
            if not aac_recovery_allowed(diagnostic):
                raise RuntimeError('Không thể trích xuất âm thanh: '+diagnostic[-1200:])
            check()
            if not source_unchanged(source, signature):
                raise RuntimeError('Nguồn âm thanh đã thay đổi khi trích xuất')
            recovered = True
            temp.unlink(missing_ok=True)
            code, retry_log = attempt(temp, True)
            reject_incomplete_source(retry_log)
            if code or any(m in retry_log.lower() for m in OUTPUT_FAILURE_MARKERS):
                raise RuntimeError('Không thể phục hồi AAC: '+retry_log[-1200:])
        try:
            with wave.open(str(temp), 'rb') as wav:
                count = wav.getnframes()
                if (wav.getnchannels(), wav.getsampwidth(), wav.getframerate()) != (1, 2, 16000) or count <= 0:
                    raise ValueError('WAV không hợp lệ')
                wav.setpos(count-1)
                if len(wav.readframes(1)) != 2:
                    raise ValueError('WAV bị cắt cụt')
        except (OSError, EOFError, wave.Error, ValueError) as exc:
            raise RuntimeError('Âm thanh đầu ra không hợp lệ') from exc
        check()
        if not source_unchanged(source, signature):
            raise RuntimeError('Nguồn âm thanh đã thay đổi khi trích xuất')
        ensure_distinct_audio_target(source, target)
        os.replace(temp, target)
    if recovered:
        logging.getLogger(__name__).warning('AAC lỗi: đã thử phục hồi; có thể mất lời hoặc lệch thời gian. Kiểm tra đầu ra.')
    return {'recovered': recovered, 'duration_seconds': count/16000}
