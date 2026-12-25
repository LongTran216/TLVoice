"""Explicit, non-destructive preview proxy export. Original remains authoritative."""
import os
import tempfile
import math
import subprocess
import time
from decimal import Decimal, InvalidOperation
from fractions import Fraction
from pathlib import Path
from .media_integrity import probe_video, source_signature, source_unchanged
from .media_compatibility import _run, _check
from .resource_runtime import background_cpu_budget
from .runtime_diagnostics import require_executable


def timeline_compatible(before, after):
    """Conservative metadata gate; not proof of identical per-frame timestamps."""
    try:
        a, b = before['video_timing'], after['video_timing']
        for meta in (a,b):
            if meta['sample_aspect_ratio'] != '1:1': return False
            if float((meta.get('tags') or {}).get('rotate',0)) != 0: return False
            if any(float(x.get('rotation',0)) != 0 for x in (meta.get('side_data_list') or [])): return False
            if Fraction(meta['avg_frame_rate']) <= 0 or Fraction(meta['avg_frame_rate']) != Fraction(meta['r_frame_rate']): return False
        if Fraction(a['avg_frame_rate']) != Fraction(b['avg_frame_rate']): return False
        if int(a['nb_frames']) <= 0 or int(a['nb_frames']) != int(b['nb_frames']): return False
        starts = [float(m['start_time']) for m in (a,b)]
        if not all(math.isfinite(v) and abs(v) <= .005 for v in starts): return False
        if abs(before['duration'] - after['duration']) > .05: return False
        audio_a, audio_b = before.get('audio_timing',[]), after.get('audio_timing',[])
        if len(audio_a) != len(audio_b): return False
        for aa, ab in zip(audio_a,audio_b):
            sa,sb,da,db = (float(aa['start_time']),float(ab['start_time']),float(aa['duration']),float(ab['duration']))
            if not all(math.isfinite(v) for v in (sa,sb,da,db)) or min(da,db)<=0 or abs(sa-sb)>.02 or abs(da-db)>.05: return False
        ratio = (after['width'] / after['height']) / (before['width'] / before['height'])
        return abs(ratio-1) <= .01
    except (ValueError, TypeError, KeyError, ZeroDivisionError, OverflowError):
        return False



def _packet_timestamps(path, *, cancel=None, limit=250_000, timeout=60):
    """Read video packet PTS without decoding frames; bound memory and runtime."""
    _check(cancel)
    with tempfile.TemporaryFile() as output:
        proc = subprocess.Popen([require_executable('ffprobe'), '-v', 'error',
            '-select_streams', 'v:0', '-show_packets', '-show_entries', 'packet=pts_time',
            '-of', 'csv=p=0', str(path)], stdout=output, stderr=subprocess.DEVNULL,
            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        deadline = time.monotonic() + timeout
        try:
            while proc.poll() is None:
                _check(cancel)
                if time.monotonic() >= deadline or os.fstat(output.fileno()).st_size > limit * 128:
                    raise ValueError('Vượt ngân sách xác minh timestamp proxy.')
                try: proc.wait(timeout=.1)
                except subprocess.TimeoutExpired: pass
            _check(cancel)
            if proc.returncode: raise ValueError('Không đọc được timestamp proxy.')
            output.seek(0)
            stamps = []
            for line in output:
                _check(cancel)
                if len(stamps) >= limit: raise ValueError('Quá nhiều timestamp.')
                try: value = Decimal(line.decode('ascii').strip().split(',')[0])
                except (InvalidOperation, UnicodeError): raise ValueError('Timestamp không hợp lệ.') from None
                if not value.is_finite(): raise ValueError('Timestamp không hữu hạn.')
                stamps.append(value)
            stamps.sort()
            if not stamps or any(a >= b for a,b in zip(stamps, stamps[1:])):
                raise ValueError('Timestamp thiếu hoặc trùng.')
            return stamps
        finally:
            if proc.poll() is None: proc.kill(); proc.wait()


def packet_timing_compatible(source, proxy, expected_frames, *, cancel=None):
    """Additional conservative gate, not a frame-content equivalence test."""
    try:
        a = _packet_timestamps(source, cancel=cancel)
        b = _packet_timestamps(proxy, cancel=cancel)
        return len(a) == len(b) == int(expected_frames) and all(
            abs(x-y) <= Decimal('0.001') for x,y in zip(a,b))
    except InterruptedError:
        raise
    except (OSError, ValueError, RuntimeError, TypeError):
        return False

def create_preview_proxy(source, target, *, cancel=None, progress=None, resolution=540):
    if resolution not in (360,540,720): raise ValueError("Độ phân giải proxy không hợp lệ")
    max_width = resolution * 16 // 9
    source, target = Path(source).resolve(strict=True), Path(target).resolve()
    if source == target or target.suffix.lower() != '.mp4' or target.exists():
        raise ValueError('Chọn file MP4 proxy mới, khác nguồn và chưa tồn tại.')
    _check(cancel)
    stamp = source_signature(source)
    before = probe_video(source)
    if before['video_streams'] != 1 or before['audio_streams'] > 1:
        raise ValueError('Proxy thử nghiệm chỉ hỗ trợ một video và tối đa một audio.')
    target.parent.mkdir(parents=True, exist_ok=True)
    threads = str(background_cpu_budget(2))
    with tempfile.TemporaryDirectory(prefix='.vnvoice-proxy-', dir=target.parent) as directory:
        staged = Path(directory)/'preview.mp4'
        if progress: progress(0, 3, 'Tạo proxy xem trước')
        _run(['-y','-threads',threads,'-filter_threads',threads,'-i',source,
              '-map','0:v:0','-map','0:a:0?','-sn','-dn',
              '-vf',f"scale='min({max_width},iw)':'min({resolution},ih)':force_original_aspect_ratio=decrease:force_divisible_by=2,setsar=1",
              '-c:v','libx264','-preset','veryfast','-crf','25','-pix_fmt','yuv420p',
              '-threads',threads,'-g','24','-fps_mode','passthrough',
              '-c:a','aac','-b:a','96k','-movflags','+faststart',staged],cancel)
        if progress: progress(1,3,'Kiểm tra proxy')
        after = probe_video(staged)
        if (after['width']>max_width or after['height']>resolution or after['audio_streams']!=before['audio_streams']
            or abs(after['duration']-before['duration'])>.15):
            raise RuntimeError('Proxy không đạt kiểm tra kích thước, track hoặc thời lượng.')
        _run(['-xerror','-threads',threads,'-i',staged,'-map','0:v:0','-map','0:a:0?','-f','null','-'],cancel)
        if progress: progress(2,3,'Xác minh timestamp và nguồn')
        metadata_ok = timeline_compatible(before,after)
        packet_ok = metadata_ok and packet_timing_compatible(source, staged, before['video_timing']['nb_frames'], cancel=cancel)
        _check(cancel)
        if not source_unchanged(source,stamp): raise RuntimeError('Nguồn thay đổi trong khi tạo proxy.')
        # Exclusive publication: never replace an existing user file.
        # Windows rename is exclusive (unlike POSIX rename), including on FAT/exFAT.
        if os.name == "nt":
            os.rename(staged,target)
        else:
            os.link(staged,target)
    if progress: progress(3,3,'Hoàn thành proxy')
    return {'path':str(target),'source':str(source),'duration':after['duration'],'width':after['width'],'height':after['height'],
            'source_signature':stamp,'proxy_signature':source_signature(target),
            'timeline_compatible':packet_ok, 'metadata_compatible':metadata_ok,
            'packet_timing_verified':packet_ok,
            'source_width':before['width'],'source_height':before['height']}
