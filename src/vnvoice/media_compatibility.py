"""Explicit, non-destructive AAC-LC compatibility conversion for single-track video."""
import json
import math
import os
import subprocess
import tempfile
from pathlib import Path
from .runtime_diagnostics import require_executable
from .media_integrity import source_signature, source_unchanged, ensure_distinct_audio_target
from .media_decode_diagnostics import inspect_log, reject_incomplete_source, AAC_RECOVERY_MARKERS


def _check(cancel):
    if cancel is not None and cancel.is_set():
        raise InterruptedError('Đã dừng chuẩn hóa âm thanh')


def _probe(path):
    result = subprocess.run([require_executable('ffprobe'), '-v', 'error', '-show_streams', '-show_format', '-of', 'json', str(path)], capture_output=True, check=True, timeout=30, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    data = json.loads(result.stdout)
    streams = data.get('streams', [])
    videos = [s for s in streams if s.get('codec_type') == 'video']
    audios = [s for s in streams if s.get('codec_type') == 'audio']
    if len(videos) != 1 or len(audios) != 1 or len(streams) != 2 or videos[0].get('disposition', {}).get('attached_pic'):
        raise ValueError('Chuẩn hóa an toàn chỉ hỗ trợ nguồn có đúng một track video và một track audio, không có track bổ sung.')
    def number(value):
        x = float(value)
        if not math.isfinite(x): raise ValueError('Metadata thời gian không hợp lệ')
        return x
    v, a = videos[0], audios[0]
    duration = number(data['format']['duration'])
    if duration <= 0: raise ValueError('Thời lượng không hợp lệ')
    return dict(duration=duration, video_codec=v['codec_name'], width=v['width'], height=v['height'], audio_codec=a['codec_name'], profile=a.get('profile',''), channels=a['channels'], rate=int(a['sample_rate']), offset=number(a['start_time'])-number(v['start_time']), video_duration=number(v['duration']), audio_duration=number(a['duration']))


def validate_compatible(source, target):
    before, after = _probe(source), _probe(target)
    if any(before[k] != after[k] for k in ('video_codec','width','height','channels')):
        raise RuntimeError('Thông số video hoặc số kênh audio thay đổi')
    if after['audio_codec'] != 'aac' or after['profile'] != 'LC' or after['rate'] != 48000:
        raise RuntimeError('Audio đầu ra không đúng AAC-LC 48 kHz')
    if any(abs(before[k]-after[k]) > .15 for k in ('duration','video_duration','audio_duration','offset')):
        raise RuntimeError('Sai lệch thời lượng hoặc đồng bộ audio/video quá 150 ms; giữ nguyên nguồn')
    return after


def _run(args, cancel):
    _check(cancel)
    with tempfile.TemporaryFile() as log:
        proc = subprocess.Popen([require_executable('ffmpeg'), '-nostdin', '-hide_banner', '-loglevel', 'warning', *map(str,args)], stdout=subprocess.DEVNULL, stderr=log, creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        try:
            while proc.poll() is None:
                _check(cancel)
                try: proc.wait(timeout=.2)
                except subprocess.TimeoutExpired: pass
            _check(cancel)
            diagnostic = inspect_log(log, lambda: _check(cancel))
            reject_incomplete_source(diagnostic)
            if proc.returncode: raise RuntimeError('FFmpeg: '+diagnostic[-2000:])
            return diagnostic
        finally:
            if proc.poll() is None:
                proc.kill(); proc.wait()


def normalize_video_audio(source, target, *, cancel=None, progress=None):
    """Copy video packets, re-encode audio only, verify before atomic publication."""
    _check(cancel)
    source, target = Path(source), Path(target)
    if source.resolve() == target.resolve() or target.suffix.lower() != '.mp4':
        raise ValueError('Chọn file MP4 đích khác nguồn.')
    ensure_distinct_audio_target(source, target)
    stamp = source_signature(source)
    before = _probe(source)
    if before['channels'] > 2:
        raise ValueError('Chưa hỗ trợ chuẩn hóa an toàn audio nhiều hơn hai kênh.')
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.vnvoice-compat-', dir=target.parent) as tmp:
        staged = Path(tmp)/'output.mp4'
        if progress: progress(0,3,'Chuẩn hóa AAC-LC')
        diagnostic = _run(['-y','-copyts','-start_at_zero','-i',source,'-map','0:v:0','-map','0:a:0','-c:v','copy','-c:a','aac','-profile:a','aac_low','-ar','48000','-b:a','192k','-movflags','+faststart',staged],cancel)
        if progress: progress(1,3,'Kiểm tra timecode')
        validate_compatible(source, staged)
        # Full strict decode of the resulting audio, not just metadata.
        if progress: progress(2,3,'Kiểm tra giải mã đầu ra')
        output_log = _run(['-xerror','-i',staged,'-map','0:a:0','-vn','-f','null','-'],cancel)
        if any(marker in output_log.lower() for marker in AAC_RECOVERY_MARKERS):
            raise RuntimeError('Đầu ra vẫn có cảnh báo giải mã AAC')
        _check(cancel)
        if not source_unchanged(source,stamp): raise RuntimeError('Nguồn thay đổi khi chuẩn hóa')
        ensure_distinct_audio_target(source, target)
        os.replace(staged,target)
    if progress: progress(3,3,'Hoàn thành chuẩn hóa')
    return {'path':str(target), 'source_warning':bool(diagnostic.strip()), 'sbr_warning':'reserved sbr' in diagnostic.lower()}


def audit_source_audio(source, *, cancel=None, progress=None):
    """Strict full-stream audio decode, without changing the source."""
    _check(cancel)
    stamp = source_signature(source)
    # Do not use the restrictive conversion probe: clean multi-track sources
    # can remain untouched. Decode all audio tracks, not just the first.
    if progress: progress(0, 1, 'Kiểm tra giải mã audio nguồn')
    try:
        diagnostic = _run(['-xerror','-i',source,'-map','0:a','-vn','-f','null','-'],cancel)
    except RuntimeError as exc:
        # Fail closed: an unrelated decode failure is not a reason to silently
        # transcode possibly damaged data.
        raise RuntimeError('Không thể kiểm tra giải mã nguồn: '+str(exc)) from exc
    _check(cancel)
    if not source_unchanged(source, stamp):
        raise RuntimeError('Nguồn thay đổi khi kiểm tra')
    reject_incomplete_source(diagnostic)
    sbr = 'reserved sbr' in diagnostic.lower()
    if progress: progress(1, 1, 'Phát hiện SBR' if sbr else 'Đã kiểm tra audio')
    return {'sbr_warning':sbr, 'other_warning':bool(diagnostic.strip()) and not sbr,
            'aac_warnings':[m for m in AAC_RECOVERY_MARKERS if m in diagnostic.lower()],
            'diagnostic':diagnostic[-2000:]}
