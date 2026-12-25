"""Bounded metadata verification and immutable source signatures."""
import json
import math
import os
import subprocess
from pathlib import Path
from .runtime_diagnostics import require_executable


def source_signature(path):
    p = Path(path).resolve(strict=True)
    s = p.stat()
    return (os.path.normcase(str(p)), s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns)


def source_unchanged(path, signature):
    try:
        return source_signature(path) == signature
    except OSError:
        return False


def ensure_distinct_audio_target(source, target):
    """Reject path aliases (including hardlinks) before publishing decoded PCM."""
    source, target = Path(source), Path(target)
    if source.resolve() == target.resolve():
        raise ValueError('Không được ghi đè nguồn âm thanh')
    try:
        same = source.samefile(target)
    except FileNotFoundError:
        return
    if same:
        raise ValueError('Không được ghi đè nguồn âm thanh')


def probe_video(path):
    p = Path(path)
    if not p.is_file() or not p.stat().st_size:
        raise RuntimeError('Video đầu ra trống hoặc không tồn tại')
    r = subprocess.run([require_executable('ffprobe'), '-v', 'error', '-show_entries',
                        'format=duration:stream=codec_type,width,height,duration,start_time,avg_frame_rate,r_frame_rate,nb_frames,sample_aspect_ratio:stream_tags=rotate:stream_side_data=rotation', '-of', 'json', str(p)],
                       check=True, capture_output=True, text=True, timeout=30,
                       creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    data = json.loads(r.stdout)
    streams = data.get('streams', [])
    video = next((s for s in streams if s.get('codec_type') == 'video'), None)
    duration = float(data.get('format', {}).get('duration', 0))
    if not video or not video.get('width', 0) or not video.get('height', 0) or not math.isfinite(duration) or duration <= 0:
        raise RuntimeError('Video không có stream hình ảnh hoặc thời lượng hợp lệ')
    return dict(duration=duration, width=video['width'], height=video['height'],
                video_streams=sum(s.get('codec_type') == 'video' for s in streams),
                audio_streams=sum(s.get('codec_type') == 'audio' for s in streams),
                subtitle_streams=sum(s.get('codec_type') == 'subtitle' for s in streams), output_bytes=p.stat().st_size,
                video_timing={k:video.get(k) for k in ('start_time','avg_frame_rate','r_frame_rate','nb_frames','sample_aspect_ratio','tags','side_data_list')},
                audio_timing=[{k:s.get(k) for k in ('start_time','duration')} for s in streams if s.get('codec_type') == 'audio'])


def validate_video(path, *, audio_required=False, soft_subtitles=False, expected_duration=None):
    evidence = probe_video(path)
    if audio_required and not evidence['audio_streams']:
        raise RuntimeError('Video đầu ra thiếu track âm thanh')
    if evidence['subtitle_streams'] != int(bool(soft_subtitles)):
        raise RuntimeError('Video đầu ra có số track phụ đề không đúng yêu cầu')
    if expected_duration is not None and abs(evidence['duration'] - expected_duration) > .25:
        raise RuntimeError('Thời lượng video đầu ra sai lệch quá 250 ms')
    return evidence
