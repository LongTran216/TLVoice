"""Shared still-image and JSON slideshow timeline engine.

Supports:
- Single still images & bounded JSON slideshow manifests (start/end or duration)
- xfade dissolve with automatic fallback to fade-through-black
- Lightweight Ken Burns slow zoom/pan motion (off / subtle / medium)
- Subtle bottom progress bar overlay for audiobook/YouTube exports
- Auto-Chapter Sync (mapping images directly to audio chapter boundaries)
- Smart aspect-ratio blur-fill recommendation
- YouTube chapters.txt + thumbnail pack exporter
- Structured Mini Storyboard timeline descriptor
"""
from __future__ import annotations
import logging
_logger = logging.getLogger(__name__)

from functools import lru_cache
import json
from pathlib import Path
import subprocess
import tempfile
import time

from .output_frame import frame_filter
from .runtime_diagnostics import require_executable

IMAGE_SUFFIXES = {'.png', '.jpg', '.jpeg', '.webp', '.bmp'}
MANIFEST_SUFFIX = '.json'
TRANSITION_STYLES = ('auto', 'xfade', 'fade_black')
KEN_BURNS_MODES = ('off', 'subtle', 'medium')
MAX_SLIDESHOW_IMAGES = 40
DURATION_TOLERANCE_SECONDS = 0.75


def is_image_source(path: str | Path) -> bool:
    return Path(path).suffix.lower() in IMAGE_SUFFIXES


def is_slideshow_manifest(path: str | Path) -> bool:
    return Path(path).suffix.lower() == MANIFEST_SUFFIX


def is_still_or_slideshow(path: str | Path) -> bool:
    return is_image_source(path) or is_slideshow_manifest(path)


def _cancel_error(message: str):
    try:
        from .task_runtime import TaskCancelled
        return TaskCancelled(message)
    except ImportError:
        return InterruptedError(message)


def _check_cancelled(*, cancel=None, stop_event=None, message: str = 'Đã hủy tạo slideshow.') -> None:
    if stop_event is not None and stop_event.is_set():
        raise _cancel_error(message)
    if cancel is not None and cancel.is_set():
        raise InterruptedError(message)


@lru_cache(maxsize=8)
def ffmpeg_has_filter(filter_name: str, ffmpeg_bin: str | None = None) -> bool:
    """Detect whether the local FFmpeg build includes a given filter."""
    binary = ffmpeg_bin or require_executable('ffmpeg')
    try:
        proc = subprocess.run(
            [binary, '-hide_banner', '-filters'],
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace',
            timeout=10,
            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
        )
        return proc.returncode == 0 and f' {filter_name} ' in proc.stdout
    except (OSError, subprocess.SubprocessError):
        return False


def ffmpeg_supports_xfade(ffmpeg_bin: str | None = None) -> bool:
    return ffmpeg_has_filter('xfade', ffmpeg_bin)


def ffmpeg_supports_zoompan(ffmpeg_bin: str | None = None) -> bool:
    return ffmpeg_has_filter('zoompan', ffmpeg_bin)


@lru_cache(maxsize=256)
def _probe_dims_cached(resolved_path: str, mtime_ns: int, size: int) -> tuple[int, int] | None:
    try:
        ffprobe_bin = require_executable('ffprobe')
        proc = subprocess.run(
            [ffprobe_bin, '-v', 'error', '-select_streams', 'v:0',
             '-show_entries', 'stream=width,height', '-of', 'json', resolved_path],
            capture_output=True, text=True, encoding='utf-8', errors='replace',
            timeout=10, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
        )
        if proc.returncode != 0:
            return None
        streams = json.loads(proc.stdout).get('streams') or []
        if not streams:
            return None
        w, h = int(streams[0].get('width') or 0), int(streams[0].get('height') or 0)
        return (w, h) if w > 0 and h > 0 else None
    except (OSError, ValueError, KeyError, json.JSONDecodeError, subprocess.SubprocessError):
        return None


def probe_image_dimensions(path: str | Path) -> tuple[int, int] | None:
    """Return (width, height) of an image/video using cached ffprobe, or None on failure."""
    try:
        p = Path(path).resolve()
        st = p.stat()
        return _probe_dims_cached(str(p), st.st_mtime_ns, st.st_size)
    except OSError:
        return None


def suggest_smart_fit(
    source_w: int,
    source_h: int,
    target_w: int,
    target_h: int,
    *,
    current_fit: str = 'contain',
    threshold: float = 1.18,
) -> tuple[str, bool]:
    """Recommend 'blur' when aspect ratio diverges significantly from the output frame.

    Returns ``(recommended_fit, diverged)``.
    """
    if min(source_w, source_h, target_w, target_h) <= 0:
        return current_fit, False
    src_ar = source_w / source_h
    tgt_ar = target_w / target_h
    ratio = max(src_ar / tgt_ar, tgt_ar / src_ar)
    if ratio >= threshold:
        return 'blur', True
    return current_fit, False


def _format_yt_timestamp(seconds: float) -> str:
    n = max(0, int(round(seconds)))
    h, rem = divmod(n, 3600)
    m, s = divmod(rem, 60)
    if h > 0:
        return f'{h}:{m:02d}:{s:02d}'
    return f'{m:02d}:{s:02d}'


def build_youtube_chapters(
    audio_paths: list[str | Path],
    chapter_durations: list[float],
    titles: list[str] | None = None,
) -> str:
    """Format YouTube-compatible chapter timestamps from audio chapter durations."""
    if not audio_paths or len(audio_paths) != len(chapter_durations):
        raise ValueError('Danh sách audio và thời lượng chương không khớp.')
    lines: list[str] = []
    cursor = 0.0
    for idx, (path, dur) in enumerate(zip(audio_paths, chapter_durations), 1):
        label = (titles[idx - 1].strip() if titles and idx - 1 < len(titles) and titles[idx - 1].strip()
                 else Path(path).stem.replace('_', ' ').strip() or f'Chương {idx}')
        lines.append(f'{_format_yt_timestamp(cursor)} {label}')
        cursor += max(0.0, float(dur))
    return '\n'.join(lines) + '\n'


def export_youtube_pack(
    output_mp4: str | Path,
    audio_paths: list[str | Path],
    chapter_durations: list[float],
    *,
    visual_source: str | Path | None = None,
    titles: list[str] | None = None,
) -> dict:
    """Write YouTube chapters.txt and extract a thumbnail JPG next to output_mp4."""
    mp4 = Path(output_mp4)
    chapters_path = mp4.with_name(f'{mp4.stem}_chapters.txt')
    chapters_text = build_youtube_chapters(audio_paths, chapter_durations, titles=titles)
    chapters_path.write_text(chapters_text, encoding='utf-8')
    result = {'chapters_path': str(chapters_path), 'thumbnail_path': None, 'chapter_count': len(audio_paths)}

    thumb_path = mp4.with_name(f'{mp4.stem}_thumb.jpg')
    source_for_thumb = Path(visual_source) if visual_source else mp4
    if source_for_thumb.is_file():
        try:
            if is_slideshow_manifest(source_for_thumb):
                entries, _t, _s = load_slideshow_manifest(source_for_thumb, require_match=False)
                if entries:
                    source_for_thumb = entries[0][0]
            ffmpeg_bin = require_executable('ffmpeg')
            proc = subprocess.run(
                [ffmpeg_bin, '-hide_banner', '-nostdin', '-y', '-i', str(source_for_thumb),
                 '-frames:v', '1', '-vf', 'scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:(ow-iw)/2:(oh-ih)/2',
                 '-q:v', '3', str(thumb_path)],
                capture_output=True, text=True, timeout=20,
                creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
            )
            if proc.returncode == 0 and thumb_path.is_file() and thumb_path.stat().st_size > 0:
                result['thumbnail_path'] = str(thumb_path)
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError):
            pass
    return result


def load_slideshow_manifest(
    manifest_path: str | Path,
    narration_duration: float | None = None,
    *,
    require_match: bool = True,
) -> tuple[list[tuple[Path, float]], float, str]:
    """Load a bounded slideshow manifest with strict, finite timeline validation."""
    import math

    path = Path(manifest_path)
    try:
        if path.stat().st_size > 2 * 1024 * 1024:
            raise ValueError('Manifest slideshow vượt giới hạn 2048 KiB.')
        def reject_non_finite(token):
            raise ValueError(f'Manifest chứa giá trị số không hữu hạn: {token}.')
        data = json.loads(path.read_text(encoding='utf-8-sig'), parse_constant=reject_non_finite)
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError(f'Không đọc được lịch slideshow JSON: {exc}') from exc

    if isinstance(data, dict):
        items = data.get('images')
        transition = data.get('transition_seconds', 0.35)
        style = str(data.get('transition_style', 'auto') or 'auto').strip().lower()
    else:
        items, transition, style = data, 0.35, 'auto'
    if style not in TRANSITION_STYLES:
        raise ValueError(f'Kiểu chuyển cảnh slideshow không hợp lệ: {style}')
    if not isinstance(items, list) or not 2 <= len(items) <= MAX_SLIDESHOW_IMAGES:
        raise ValueError(f'Slideshow cần từ 2 đến {MAX_SLIDESHOW_IMAGES} ảnh trong trường images.')
    if isinstance(transition, bool):
        raise ValueError('transition_seconds phải là số hữu hạn.')
    try:
        transition = float(transition)
    except (TypeError, ValueError):
        raise ValueError('transition_seconds phải là số.')
    if not math.isfinite(transition) or not 0 <= transition <= 1.0:
        raise ValueError('Chuyển cảnh phải là số hữu hạn từ 0 đến 1 giây.')

    has_timecodes = any(isinstance(item, dict) and ('start' in item or 'end' in item) for item in items)
    result: list[tuple[Path, float]] = []
    cursor = 0.0
    for index, item in enumerate(items, 1):
        if not isinstance(item, dict) or not isinstance(item.get('image'), str) or not item['image'].strip():
            raise ValueError(f'Mục ảnh {index} cần trường image.')
        image = Path(item['image'])
        if not image.is_absolute():
            image = path.parent / image
        image = image.resolve()
        if image.suffix.lower() not in IMAGE_SUFFIXES:
            raise ValueError(f'Mục ảnh {index} không phải định dạng ảnh được hỗ trợ.')
        if not image.is_file():
            raise FileNotFoundError(f'Không tìm thấy ảnh slideshow: {image}')

        if has_timecodes:
            if 'start' not in item or 'end' not in item or 'duration' in item:
                raise ValueError(f'Mục ảnh {index} phải khai báo thống nhất start/end, không trộn duration.')
            if isinstance(item['start'], bool) or isinstance(item['end'], bool):
                raise ValueError(f'Timecode ảnh {index} phải là số hữu hạn.')
            try:
                start, end = float(item['start']), float(item['end'])
            except (TypeError, ValueError):
                raise ValueError(f'Mục ảnh {index} cần cả start và end (giây).')
            if not math.isfinite(start) or not math.isfinite(end):
                raise ValueError(f'Timecode ảnh {index} phải là số hữu hạn.')
            if abs(start - cursor) > 0.002 or end <= start:
                raise ValueError(f'Timecode ảnh {index} phải liên tục (sai số tối đa 2 ms), không chồng lấn hoặc bỏ trống.')
            duration = end - start
            cursor = end
        else:
            if 'duration' not in item or 'start' in item or 'end' in item:
                raise ValueError(f'Mục ảnh {index} phải khai báo duration hoặc start/end, không trộn hai dạng.')
            if isinstance(item['duration'], bool):
                raise ValueError(f'Thời lượng ảnh {index} phải là số hữu hạn.')
            try:
                duration = float(item['duration'])
            except (TypeError, ValueError):
                raise ValueError(f'Mục ảnh {index} cần duration tính bằng giây.')
            if not math.isfinite(duration):
                raise ValueError(f'Thời lượng ảnh {index} phải là số hữu hạn.')
        if not 1 <= duration <= 3600:
            raise ValueError(f'Thời lượng ảnh {index} phải từ 1 đến 3600 giây.')
        result.append((image, duration))

    if transition and any(duration < transition * 2 for _, duration in result):
        raise ValueError('Mỗi ảnh phải dài ít nhất gấp đôi thời lượng chuyển cảnh.')
    output_duration = sum(duration for _, duration in result)
    if require_match and narration_duration is not None:
        if has_timecodes and abs(cursor - narration_duration) > DURATION_TOLERANCE_SECONDS:
            raise ValueError(f'Timecode cuối {cursor:.2f}s không khớp thuyết minh {narration_duration:.2f}s.')
        if abs(output_duration - narration_duration) > DURATION_TOLERANCE_SECONDS:
            raise ValueError(
                f'Tổng thời lượng slideshow là {output_duration:.2f}s, '
                f'không khớp thuyết minh {narration_duration:.2f}s (sai số tối đa {DURATION_TOLERANCE_SECONDS:.2f}s).'
            )
    return result, transition, style


def rescale_slideshow_entries(
    entries: list[tuple[Path, float]],
    target_duration: float,
    transition: float = 0.0,
) -> tuple[list[tuple[Path, float]], float]:
    """Proportionally rescale slideshow entries to match target_duration exactly."""
    if not entries or target_duration <= 0:
        return entries, transition
    current_total = sum(d for _, d in entries)
    if current_total <= 0 or abs(current_total - target_duration) <= 0.02:
        safe_t = min(transition, min(d for _, d in entries) / 2.2) if transition > 0 else 0.0
        return entries, max(0.0, round(safe_t, 3))
    scale = target_duration / current_total
    scaled: list[tuple[Path, float]] = []
    used = 0.0
    for idx, (img, dur) in enumerate(entries):
        if idx == len(entries) - 1:
            new_dur = max(0.25, target_duration - used)
        else:
            new_dur = max(0.25, dur * scale)
            used += new_dur
        scaled.append((img, new_dur))
    min_dur = min(d for _, d in scaled)
    safe_t = min(transition, min_dur / 2.2) if transition > 0 else 0.0
    return scaled, max(0.0, round(safe_t, 3))


def slice_slideshow_entries(
    entries: list[tuple[Path, float]],
    max_seconds: float,
    transition: float = 0.0,
) -> tuple[list[tuple[Path, float]], float]:
    """Slice only the slides visible inside [0, max_seconds] for instant previews."""
    if not entries or max_seconds <= 0:
        return entries, transition
    sliced: list[tuple[Path, float]] = []
    acc = 0.0
    for img, dur in entries:
        remaining = max_seconds - acc
        if remaining <= 0.01:
            break
        take = min(dur, remaining)
        sliced.append((img, take))
        acc += take
    if not sliced:
        return [entries[0]], 0.0
    if len(sliced) == 1:
        return sliced, 0.0
    min_dur = min(d for _, d in sliced)
    safe_t = min(transition, min_dur / 2.2) if transition > 0 else 0.0
    return sliced, max(0.0, round(safe_t, 3))


def _codec_args(codec: str, preset: str, crf: int, fps: int, threads: int) -> list[str]:
    """Build encoder args matching long_video_composer so downstream mux needs zero re-encode."""
    enc = 'libx265' if codec == 'hevc' else 'libx264'
    args = [
        '-c:v', enc, '-preset', preset, '-crf', str(crf),
        '-threads', str(threads), '-g', str(fps * 2), '-bf', '0',
        '-pix_fmt', 'yuv420p',
    ]
    if codec == 'hevc':
        args += ['-x265-params', f'pools={threads}:frame-threads=1:log-level=error', '-tag:v', 'hvc1']
    return args


def describe_slideshow_timeline(
    manifest_path: str | Path,
    narration_duration: float | None = None,
    *,
    target_width: int = 1280,
    target_height: int = 720,
    probe_dimensions: bool = False,
) -> dict:
    """Return a structured summary dict suitable for UI timeline & Mini Storyboard preview."""
    entries, transition, style = load_slideshow_manifest(
        manifest_path, narration_duration, require_match=False
    )
    cursor = 0.0
    items = []
    aspect_warnings = 0
    for index, (image, duration) in enumerate(entries, 1):
        dims = probe_image_dimensions(image) if probe_dimensions else None
        rec_fit, diverged = (suggest_smart_fit(dims[0], dims[1], target_width, target_height)
                             if dims else ('contain', False))
        if diverged:
            aspect_warnings += 1
        items.append({
            'index': index,
            'name': image.name,
            'path': str(image),
            'start': round(cursor, 3),
            'end': round(cursor + duration, 3),
            'duration': round(duration, 3),
            'dimensions': dims,
            'recommended_fit': rec_fit,
            'aspect_mismatch': diverged,
        })
        cursor += duration
    delta = None if narration_duration is None else round(cursor - narration_duration, 3)
    return {
        'items': items,
        'count': len(items),
        'total_seconds': round(cursor, 3),
        'transition_seconds': transition,
        'transition_style': style,
        'delta_seconds': delta,
        'matches_audio': None if delta is None else abs(delta) <= DURATION_TOLERANCE_SECONDS,
        'aspect_warnings': aspect_warnings,
    }


def analyze_slideshow_visuals(manifest_path: str | Path, *, target_width: int = 1280, target_height: int = 720) -> dict:
    """Inspect image dimensions and byte-identical duplicates without decoding full frames."""
    import hashlib
    summary = describe_slideshow_timeline(
        manifest_path, target_width=target_width, target_height=target_height, probe_dimensions=True
    )
    hashes: dict[str, list[int]] = {}
    for item in summary['items']:
        digest = hashlib.sha256()
        with Path(item['path']).open('rb') as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b''):
                digest.update(chunk)
        hashes.setdefault(digest.hexdigest(), []).append(item['index'])
    duplicates = [indices for indices in hashes.values() if len(indices) > 1]
    return {
        'count': summary['count'],
        'total_seconds': summary['total_seconds'],
        'aspect_warnings': summary['aspect_warnings'],
        'duplicate_groups': duplicates,
        'items': summary['items'],
    }


def build_slideshow_manifest_payload(
    image_paths: list[str | Path],
    total_duration: float,
    *,
    relative_to: Path | None = None,
    transition_seconds: float = 0.35,
    transition_style: str = 'auto',
    ken_burns: str = 'off',
) -> dict:
    """Build a contiguous start/end JSON manifest evenly divided across total_duration."""
    if not 2 <= len(image_paths) <= MAX_SLIDESHOW_IMAGES:
        raise ValueError(f'Chọn từ 2 đến {MAX_SLIDESHOW_IMAGES} ảnh để tạo slideshow.')
    if total_duration < len(image_paths):
        raise ValueError('Thời lượng audio quá ngắn so với số lượng ảnh (tối thiểu 1 giây mỗi ảnh).')
    if transition_style not in TRANSITION_STYLES:
        raise ValueError(f'Kiểu chuyển cảnh không hợp lệ: {transition_style}')
    if ken_burns not in KEN_BURNS_MODES:
        raise ValueError(f'Chế độ Ken Burns không hợp lệ: {ken_burns}')
    slot = total_duration / len(image_paths)
    safe_transition = max(0.0, min(float(transition_seconds), 1.0, slot / 2.2))
    images = []
    cursor = 0.0
    for idx, raw in enumerate(image_paths):
        p = Path(raw).resolve()
        if relative_to is not None:
            try:
                image_ref = p.relative_to(relative_to.resolve()).as_posix()
            except ValueError:
                image_ref = str(p)
        else:
            image_ref = str(p)
        end = total_duration if idx == len(image_paths) - 1 else round(cursor + slot, 3)
        images.append({
            'image': image_ref,
            'start': round(cursor, 3),
            'end': round(end, 3),
        })
        cursor = end
    return {
        'transition_seconds': round(safe_transition, 3),
        'transition_style': transition_style,
        'ken_burns': ken_burns,
        'images': images,
    }


def build_auto_chapter_manifest(
    image_paths: list[str | Path],
    chapter_durations: list[float],
    *,
    chapter_titles: list[str] | None = None,
    relative_to: Path | None = None,
    transition_seconds: float = 0.35,
    transition_style: str = 'auto',
    ken_burns: str = 'subtle',
) -> dict:
    """Automatically bind images to exact audio chapter boundaries.

    - If len(images) == len(chapters): 1-to-1 sync with each chapter.
    - If len(images) < len(chapters): cycles/reuses the last image across remaining chapters.
    - If len(images) > len(chapters): groups evenly across total duration.
    """
    if not image_paths:
        raise ValueError('Cần ít nhất 1 ảnh để đồng bộ theo chương.')
    if not chapter_durations or any(d <= 0 for d in chapter_durations):
        raise ValueError('Thời lượng các chương audio phải lớn hơn 0.')
    if len(image_paths) > MAX_SLIDESHOW_IMAGES:
        raise ValueError(f'Tối đa {MAX_SLIDESHOW_IMAGES} ảnh mỗi manifest.')
    total = sum(chapter_durations)
    if len(image_paths) > len(chapter_durations):
        return build_slideshow_manifest_payload(
            image_paths, total, relative_to=relative_to,
            transition_seconds=transition_seconds, transition_style=transition_style, ken_burns=ken_burns,
        )
    if len(chapter_durations) < 2 and len(image_paths) == 1:
        raise ValueError('Auto-Chapter Sync cho manifest JSON cần ít nhất 2 chương audio hoặc 2 ảnh.')

    min_dur = min(chapter_durations)
    safe_transition = max(0.0, min(float(transition_seconds), 1.0, min_dur / 2.2))
    images = []
    cursor = 0.0
    for idx, dur in enumerate(chapter_durations):
        raw = image_paths[idx] if idx < len(image_paths) else image_paths[-1]
        p = Path(raw).resolve()
        if relative_to is not None:
            try:
                image_ref = p.relative_to(relative_to.resolve()).as_posix()
            except ValueError:
                image_ref = str(p)
        else:
            image_ref = str(p)
        end = total if idx == len(chapter_durations) - 1 else cursor + dur
        entry: dict = {
            'image': image_ref,
            'start': round(cursor, 3),
            'end': round(end, 3),
        }
        if chapter_titles and idx < len(chapter_titles) and chapter_titles[idx]:
            entry['label'] = str(chapter_titles[idx])
        images.append(entry)
        cursor = end
    return {
        'auto_chapter_sync': True,
        'transition_seconds': round(safe_transition, 3),
        'transition_style': transition_style,
        'ken_burns': ken_burns,
        'images': images,
    }


def _ken_burns_filter(
    mode: str,
    clip_len: float,
    width: int,
    height: int,
    fps: int,
    index: int,
) -> str:
    """Return a gentle, bounded zoompan filter expression for still images."""
    if mode not in ('subtle', 'medium') or not ffmpeg_supports_zoompan():
        return ''
    total_frames = max(2, int(round(clip_len * fps)))
    max_zoom = 1.06 if mode == 'subtle' else 1.14
    step = (max_zoom - 1.0) / total_frames
    # Alternate subtle zoom-in and zoom-out across slides for visual variety.
    if index % 2 == 0:
        z_expr = f"min(zoom+{step:.6f},{max_zoom:.3f})"
    else:
        z_expr = f"if(eq(on,1),{max_zoom:.3f},max(1.0,zoom-{step:.6f}))"
    return (
        f",zoompan=z='{z_expr}':d=1:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
        f":s={width}x{height}:fps={fps}"
    )


def _progress_bar_filter(
    label_in: str,
    label_out: str,
    total_duration: float,
    height: int,
    fps: int = 25,
) -> list[str]:
    """Overlay a slim bottom progress bar synchronized to total_duration."""
    bar_h = max(4, min(8, height // 140))
    safe_dur = max(0.1, float(total_duration))
    return [
        f'[{label_in}]drawbox=x=0:y=ih-{bar_h}:w=iw:h={bar_h}:color=white@0.20:t=fill[pb_bg]',
        f'color=c=0x10b981:s=2x{bar_h}:r={fps}:d={safe_dur:.3f}[pb_src]',
        f'[pb_src][pb_bg]scale2ref=w=iw:h={bar_h}[pb_fill][pb_base]',
        f"[pb_base][pb_fill]overlay=x='-w+w*min(1,t/{safe_dur:.3f})':y=H-{bar_h}:shortest=1[{label_out}]",
    ]


def _run_ffmpeg_cancelable(cmd: list[str], *, cancel=None, stop_event=None, error_prefix: str = 'Không thể tạo slideshow: ') -> None:
    # Write stderr to a temp file instead of PIPE to prevent OS pipe-buffer deadlocks on Windows.
    run_cmd = list(cmd)
    if run_cmd and 'ffmpeg' in Path(run_cmd[0]).name.lower() and '-nostats' not in run_cmd:
        run_cmd.insert(1, '-nostats')
    with tempfile.TemporaryFile() as err_file:
        proc = subprocess.Popen(
            run_cmd,
            stdout=subprocess.DEVNULL,
            stderr=err_file,
            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
        )
        try:
            while proc.poll() is None:
                _check_cancelled(cancel=cancel, stop_event=stop_event)
                time.sleep(0.15)
        except BaseException:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
            raise
        if proc.returncode:
            err_file.seek(0, 2)
            size = err_file.tell()
            err_file.seek(max(0, size - 4096))
            stderr = err_file.read().decode('utf-8', errors='replace')
            raise RuntimeError(error_prefix + stderr[-1600:])
    _check_cancelled(cancel=cancel, stop_event=stop_event)


def _slideshow_filter_graph(
    entries: list[tuple[Path, float]],
    transition: float,
    *,
    width: int,
    height: int,
    fps: int,
    fit: str,
    use_xfade: bool,
    ken_burns: str = 'off',
    progress_bar: bool = False,
    total_duration: float | None = None,
) -> tuple[list[str], str]:
    base_vf = frame_filter(width, height, fit)
    input_args: list[str] = []
    filters: list[str] = []
    eff_total = total_duration if total_duration is not None else sum(d for _, d in entries)

    if use_xfade and transition > 0 and len(entries) >= 2:
        for i, (image, duration) in enumerate(entries):
            clip_len = duration + (transition if i < len(entries) - 1 else 0.0)
            kb = _ken_burns_filter(ken_burns, clip_len, width, height, fps, i)
            input_args += ['-loop', '1', '-framerate', str(fps), '-t', f'{clip_len:.3f}', '-i', str(image)]
            filters.append(
                f'[{i}:v]{base_vf}{kb},fps={fps},format=yuv420p,'
                f'trim=duration={clip_len:.3f},setpts=PTS-STARTPTS[v{i}]'
            )
        prev = 'v0'
        offset = entries[0][1]
        for i in range(1, len(entries)):
            is_last = i == len(entries) - 1
            out_label = ('rawout' if progress_bar else 'outv') if is_last else f'xf{i}'
            filters.append(
                f'[{prev}][v{i}]xfade=transition=fade:duration={transition:.3f}:offset={offset:.3f}[{out_label}]'
            )
            prev = out_label
            offset += entries[i][1]
        if progress_bar:
            filters.extend(_progress_bar_filter('rawout', 'outv', eff_total, height, fps))
        return input_args, ';'.join(filters)

    for i, (image, duration) in enumerate(entries):
        kb = _ken_burns_filter(ken_burns, duration, width, height, fps, i)
        input_args += ['-loop', '1', '-framerate', str(fps), '-t', f'{duration:.3f}', '-i', str(image)]
        fade = ''
        if transition > 0:
            if i > 0:
                fade += f',fade=t=in:st=0:d={transition:.3f}'
            if i < len(entries) - 1:
                fade += f',fade=t=out:st={max(0.0, duration - transition):.3f}:d={transition:.3f}'
        filters.append(
            f'[{i}:v]{base_vf}{kb},fps={fps},format=yuv420p,'
            f'trim=duration={duration:.3f},setpts=PTS-STARTPTS{fade}[v{i}]'
        )
    concat_inputs = ''.join(f'[v{i}]' for i in range(len(entries)))
    concat_out = 'rawout' if progress_bar else 'outv'
    filters.append(f'{concat_inputs}concat=n={len(entries)}:v=1:a=0[{concat_out}]')
    if progress_bar:
        filters.extend(_progress_bar_filter('rawout', 'outv', eff_total, height, fps))
    return input_args, ';'.join(filters)


def render_still_image_video(
    image: str | Path,
    output: str | Path,
    duration: float,
    *,
    width: int = 1280,
    height: int = 720,
    fps: int = 25,
    fit: str = 'contain',
    ken_burns: str = 'off',
    progress_bar: bool = False,
    preset: str = 'veryfast',
    crf: int = 22,
    threads: int = 2,
    codec: str = 'h264',
    cancel=None,
    stop_event=None,
) -> str:
    """Encode a single still image as a constant-frame-rate H.264/HEVC MP4."""
    _check_cancelled(cancel=cancel, stop_event=stop_event)
    ffmpeg_bin = require_executable('ffmpeg')
    kb = _ken_burns_filter(ken_burns, duration, width, height, fps, 0)
    base_vf = f'{frame_filter(width, height, fit)}{kb},fps={fps},format=yuv420p'
    if progress_bar:
        graph = f'[0:v]{base_vf}[rawout];' + ';'.join(_progress_bar_filter('rawout', 'outv', duration, height, fps))
        cmd = [
            ffmpeg_bin, '-hide_banner', '-nostdin', '-y',
            '-loop', '1', '-framerate', str(fps), '-t', f'{duration:.3f}', '-i', str(image),
            '-filter_complex', graph, '-map', '[outv]', '-t', f'{duration:.3f}', '-an',
            *_codec_args(codec, preset, crf, fps, threads),
            '-movflags', '+faststart', str(output),
        ]
    else:
        cmd = [
            ffmpeg_bin, '-hide_banner', '-nostdin', '-y',
            '-loop', '1', '-framerate', str(fps), '-i', str(image),
            '-vf', base_vf, '-t', f'{duration:.3f}', '-an',
            *_codec_args(codec, preset, crf, fps, threads),
            '-movflags', '+faststart', str(output),
        ]
    _run_ffmpeg_cancelable(cmd, cancel=cancel, stop_event=stop_event, error_prefix='Không thể tạo video từ ảnh tĩnh: ')
    return str(output)


def render_slideshow_video(
    manifest_path: str | Path,
    output: str | Path,
    narration_duration: float | None = None,
    *,
    width: int = 1280,
    height: int = 720,
    fps: int = 25,
    fit: str = 'contain',
    transition_style: str = 'auto',
    ken_burns: str = 'off',
    progress_bar: bool = False,
    require_match: bool = True,
    auto_fit: bool = False,
    max_seconds: float | None = None,
    codec: str = 'h264',
    preset: str = 'veryfast',
    crf: int = 22,
    threads: int = 2,
    cancel=None,
    stop_event=None,
) -> tuple[str, str]:
    """Render a slideshow MP4 using xfade dissolve with safe fade-through-black fallback.

    Returns ``(output_path, used_transition_mode)``.
    """
    entries, transition, manifest_style = load_slideshow_manifest(
        manifest_path, narration_duration, require_match=(require_match and not auto_fit and max_seconds is None)
    )
    if auto_fit and narration_duration is not None and narration_duration > 0:
        entries, transition = rescale_slideshow_entries(entries, narration_duration, transition)
    target_duration = narration_duration if narration_duration is not None else sum(d for _, d in entries)
    if max_seconds is not None and max_seconds > 0 and max_seconds < target_duration:
        entries, transition = slice_slideshow_entries(entries, max_seconds, transition)
        target_duration = sum(d for _, d in entries)
    chosen_style = transition_style if transition_style in TRANSITION_STYLES and transition_style != 'auto' else manifest_style
    if ken_burns not in KEN_BURNS_MODES:
        raise ValueError(f'Chế độ Ken Burns không hợp lệ: {ken_burns}')
    ffmpeg_bin = require_executable('ffmpeg')
    want_xfade = transition > 0 and chosen_style in ('auto', 'xfade') and ffmpeg_supports_xfade(ffmpeg_bin)

    def _execute(use_xfade: bool) -> None:
        input_args, graph = _slideshow_filter_graph(
            entries, transition, width=width, height=height, fps=fps, fit=fit,
            use_xfade=use_xfade, ken_burns=ken_burns, progress_bar=progress_bar,
            total_duration=target_duration,
        )
        cmd = [
            ffmpeg_bin, '-hide_banner', '-nostdin', '-y',
            *input_args,
            '-filter_complex', graph, '-map', '[outv]', '-an',
            *_codec_args(codec, preset, crf, fps, threads),
            '-t', f'{target_duration:.3f}', '-movflags', '+faststart', str(output),
        ]
        _run_ffmpeg_cancelable(cmd, cancel=cancel, stop_event=stop_event)

    if want_xfade:
        try:
            _execute(True)
            return str(output), 'xfade'
        except RuntimeError:
            _check_cancelled(cancel=cancel, stop_event=stop_event)
            if chosen_style == 'xfade':
                raise
    _execute(False)
    return str(output), 'fade_black'
