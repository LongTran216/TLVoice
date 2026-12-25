"""Borderless, flexible audio waveform visualizers (horizontal/vertical, size, length, opacity)."""
from __future__ import annotations

import array
import logging
import math
import subprocess
import wave
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

logger = logging.getLogger(__name__)

WAVEFORM_STYLES = ('off', 'bars', 'mirror', 'line', 'pulse', 'spectrum')
WAVEFORM_ORIENTATIONS = ('horizontal', 'vertical')
WAVEFORM_POSITIONS = ('bottom', 'center', 'top', 'left', 'right')

WAVEFORM_STYLE_OPTIONS: Tuple[Tuple[str, str], ...] = (
    ('Tắt (nhanh nhất)', 'off'),
    ('Cột EQ nổi (Minimal Bars)', 'bars'),
    ('Sóng gương Studio (Center)', 'mirror'),
    ('Sóng mảnh Neon (Clean Line)', 'line'),
    ('Sóng nhịp mượt (Fluid Wave)', 'pulse'),
    ('Dải quang phổ mảnh (Spectrum)', 'spectrum'),
)

WAVEFORM_ORIENTATION_OPTIONS: Tuple[Tuple[str, str], ...] = (
    ('Ngang', 'horizontal'),
    ('Dọc', 'vertical'),
)

WAVEFORM_POSITION_OPTIONS: Tuple[Tuple[str, str], ...] = (
    ('Đáy', 'bottom'),
    ('Giữa', 'center'),
    ('Trên', 'top'),
    ('Trái', 'left'),
    ('Phải', 'right'),
)

WAVEFORM_COLOR_OPTIONS: Tuple[Tuple[str, str], ...] = (
    ('Trắng tinh', 'white'),
    ('Xanh ngọc', 'emerald'),
    ('Xanh dương', 'sky'),
    ('Vàng hổ phách', 'amber'),
    ('Hồng san hô', 'rose'),
)

# Smart 1-click presets for common video/podcast/vertical formats.
WAVEFORM_PRESETS: Dict[str, dict] = {
    'bottom_slim': {
        'label': 'Đáy mảnh tinh tế',
        'style': 'bars',
        'orientation': 'horizontal',
        'position': 'bottom',
        'size': 75,
        'length': 65,
        'opacity': 92,
    },
    'podcast_center': {
        'label': 'Giữa Podcast',
        'style': 'mirror',
        'orientation': 'horizontal',
        'position': 'center',
        'size': 125,
        'length': 78,
        'opacity': 95,
    },
    'left_vertical': {
        'label': 'Dọc biên trái',
        'style': 'bars',
        'orientation': 'vertical',
        'position': 'left',
        'size': 85,
        'length': 68,
        'opacity': 92,
    },
    'right_vertical': {
        'label': 'Dọc biên phải',
        'style': 'mirror',
        'orientation': 'vertical',
        'position': 'right',
        'size': 85,
        'length': 68,
        'opacity': 92,
    },
    'full_neon': {
        'label': 'Dài toàn khung (Neon)',
        'style': 'line',
        'orientation': 'horizontal',
        'position': 'bottom',
        'size': 90,
        'length': 96,
        'opacity': 92,
    },
    'top_minimal': {
        'label': 'Đỉnh gọn (Reels/TikTok)',
        'style': 'bars',
        'orientation': 'horizontal',
        'position': 'top',
        'size': 70,
        'length': 55,
        'opacity': 88,
    },
}

WAVEFORM_COLORS = {
    'emerald': '0x10b981',
    'sky': '0x38bdf8',
    'amber': '0xf59e0b',
    'rose': '0xfb7185',
    'white': '0xf8fafc',
}

WAVEFORM_COLOR_HEX = {
    'emerald': '#10b981',
    'sky': '#38bdf8',
    'amber': '#f59e0b',
    'rose': '#fb7185',
    'white': '#f8fafc',
}

_SPECTRUM_COLOR_MAP = {
    'emerald': 'moreland',
    'sky': 'nebulae',
    'amber': 'fire',
    'rose': 'rainbow',
    'white': 'intensity',
}


import re as _re


def normalize_hex_color(value: str) -> str:
    """Return lowercase '#rrggbb' or '' if empty/invalid."""
    s = (value or '').strip().lower()
    if not s:
        return ''
    if s.startswith('0x'):
        s = '#' + s[2:]
    elif not s.startswith('#'):
        s = '#' + s
    if _re.fullmatch(r'#[0-9a-f]{6}', s):
        return s
    return ''


def resolve_waveform_hex(color: str = 'white', custom_hex: str = '') -> str:
    norm = normalize_hex_color(custom_hex)
    return norm if norm else WAVEFORM_COLOR_HEX.get(color, '#f8fafc')


def resolve_waveform_ff_color(color: str = 'white', custom_hex: str = '') -> str:
    norm = normalize_hex_color(custom_hex)
    return ('0x' + norm[1:]) if norm else WAVEFORM_COLORS.get(color, '0xf8fafc')


def _even(n: int, minimum: int = 16) -> int:
    val = max(minimum, int(n))
    return val if val % 2 == 0 else val - 1


def clamp_waveform_tuning(size: int = 100, length: int = 84, opacity: int = 95) -> Tuple[int, int, int]:
    """Clamp user-selected percentage parameters to safe bounds."""
    return (
        max(40, min(200, int(size))),
        max(25, min(100, int(length))),
        max(30, min(100, int(opacity))),
    )


def waveform_geometry(
    width: int,
    height: int,
    *,
    orientation: str = 'horizontal',
    position: str = 'bottom',
    size: int = 100,
    length: int = 84,
    progress_bar: bool = False,
    pos_x: int = -1,
    pos_y: int = -1,
) -> Tuple[int, int, int, int, int, int]:
    """Return even (gen_w, gen_h, box_w, box_h, x, y).

    (gen_w, gen_h) is the pre-rotation FFmpeg buffer size.
    (box_w, box_h, x, y) is the final placed rectangle inside the frame.
    """
    if orientation not in WAVEFORM_ORIENTATIONS:
        orientation = 'horizontal'
    if position not in WAVEFORM_POSITIONS:
        position = 'bottom' if orientation == 'horizontal' else 'left'
    size_pct, len_pct, _op = clamp_waveform_tuning(size, length, 95)
    pb_margin = max(12, round(height * 0.02)) if progress_bar else 0

    if orientation == 'vertical':
        # Length spans vertical height; thickness spans horizontal width.
        usable_h = max(80, height - pb_margin - max(16, round(height * 0.06)))
        gen_w = _even(min(height - 16, round(usable_h * (len_pct / 100.0))), 80)
        base_thick = height * 0.11 if width >= height else width * 0.14
        gen_h = _even(min(max(44, round(width * 0.36)), max(28, round(base_thick * (size_pct / 100.0)))), 28)
        box_w, box_h = gen_h, gen_w
        pad_side = max(16, round(width * 0.04))
        if position == 'left':
            x = _even(pad_side, 0)
        elif position == 'right':
            x = _even(max(0, width - box_w - pad_side), 0)
        else:
            x = _even((width - box_w) // 2, 0)
        if position == 'top':
            y = _even(max(12, round(height * 0.05)), 0)
        elif position == 'bottom':
            y = _even(max(0, height - box_h - max(14, round(height * 0.04)) - pb_margin), 0)
        else:
            y = _even((height - box_h) // 2, 0)
        if 0 <= int(pos_x) <= 100:
            x = _even(max(0, min(width - box_w, round(width * (int(pos_x) / 100.0) - box_w / 2.0))), 0)
        if 0 <= int(pos_y) <= 100:
            y = _even(max(0, min(height - box_h, round(height * (int(pos_y) / 100.0) - box_h / 2.0))), 0)
        return gen_w, gen_h, box_w, box_h, x, y

    # Horizontal orientation
    gen_w = _even(min(width - 16, round(width * (len_pct / 100.0))), 80)
    base_thick = height * 0.13 if width >= height else height * 0.09
    gen_h = _even(min(max(56, round(height * 0.38)), max(28, round(base_thick * (size_pct / 100.0)))), 28)
    box_w, box_h = gen_w, gen_h
    pad_side = max(16, round(width * 0.04))
    if position == 'left':
        x = _even(pad_side, 0)
    elif position == 'right':
        x = _even(max(0, width - box_w - pad_side), 0)
    else:
        x = _even((width - box_w) // 2, 0)
    if position == 'center':
        y = _even((height - box_h) // 2, 0)
    elif position == 'top':
        y = _even(max(14, round(height * 0.045)), 0)
    else:
        bottom_pad = max(16, round(height * 0.04)) + pb_margin
        y = _even(max(0, height - box_h - bottom_pad), 0)
    if 0 <= int(pos_x) <= 100:
        x = _even(max(0, min(width - box_w, round(width * (int(pos_x) / 100.0) - box_w / 2.0))), 0)
    if 0 <= int(pos_y) <= 100:
        y = _even(max(0, min(height - box_h, round(height * (int(pos_y) / 100.0) - box_h / 2.0))), 0)
    return gen_w, gen_h, box_w, box_h, x, y


def build_waveform_filter_chain(
    audio_label: str,
    video_label: str,
    out_label: str,
    *,
    style: str,
    color: str = 'white',
    orientation: str = 'horizontal',
    position: str = 'bottom',
    size: int = 100,
    length: int = 84,
    opacity: int = 95,
    custom_hex: str = '',
    pos_x: int = -1,
    pos_y: int = -1,
    width: int,
    height: int,
    fps: int,
    progress_bar: bool = False,
) -> str:
    """Build a borderless FFmpeg waveform overlay filter chain with orientation/size/length/opacity."""
    if style not in WAVEFORM_STYLES:
        raise ValueError(f'Kiểu sóng âm không hỗ trợ: {style}')
    if style == 'off':
        return f'[{video_label}]null[{out_label}]'
    if color not in WAVEFORM_COLORS:
        raise ValueError(f'Màu sóng âm không hỗ trợ: {color}')
    if orientation not in WAVEFORM_ORIENTATIONS:
        raise ValueError(f'Hướng sóng âm không hỗ trợ: {orientation}')
    if position not in WAVEFORM_POSITIONS:
        raise ValueError(f'Vị trí sóng âm không hỗ trợ: {position}')

    _sz, _ln, op_pct = clamp_waveform_tuning(size, length, opacity)
    gen_w, gen_h, _box_w, _box_h, x, y = waveform_geometry(
        width,
        height,
        orientation=orientation,
        position=position,
        size=size,
        length=length,
        progress_bar=progress_bar,
        pos_x=pos_x,
        pos_y=pos_y,
    )
    ff_color = resolve_waveform_ff_color(color, custom_hex)
    fps_val = max(10, min(60, int(fps)))

    if style == 'line':
        gen = (
            f'showwaves=s={gen_w}x{gen_h}:mode=line:rate={fps_val}'
            f':colors={ff_color}:scale=sqrt:draw=full'
        )
        key = 'colorkey=0x000000:0.10:0.06'
    elif style == 'mirror':
        gen = (
            f'showwaves=s={gen_w}x{gen_h}:mode=cline:rate={fps_val}'
            f':colors={ff_color}:scale=sqrt:draw=full'
        )
        key = 'colorkey=0x000000:0.10:0.06'
    elif style == 'pulse':
        gen = (
            f'showwaves=s={gen_w}x{gen_h}:mode=p2p:rate={fps_val}'
            f':colors={ff_color}:scale=cbrt:draw=full'
        )
        key = 'colorkey=0x000000:0.10:0.06'
    elif style == 'bars':
        gen = (
            f'showfreqs=s={gen_w}x{gen_h}:mode=bar:fscale=log:ascale=cbrt'
            f':win_size=512:averaging=3:colors={ff_color}:cmode=combined,'
            f'fps={fps_val}'
        )
        key = 'colorkey=0x000000:0.12:0.06'
    else:  # spectrum
        spec_palette = _SPECTRUM_COLOR_MAP.get(color, 'intensity')
        gen = (
            f'showspectrum=s={gen_w}x{gen_h}:slide=scroll:mode=combined'
            f':color={spec_palette}:scale=cbrt:legend=0:fps={fps_val}'
        )
        key = 'colorkey=0x000000:0.15:0.10'

    extras = []
    if orientation == 'vertical':
        # transpose=1 (CW): base on left edge shooting right; transpose=2 (CCW): base on right edge shooting left.
        extras.append('transpose=2' if position == 'right' else 'transpose=1')
    if op_pct < 100:
        extras.append(f'colorchannelmixer=aa={op_pct / 100.0:.2f}')
    extra_chain = (',' + ','.join(extras)) if extras else ''

    wave_label = '_wf_layer'
    return (
        f'[{audio_label}]aformat=channel_layouts=mono,{gen},format=rgba,{key}{extra_chain}[{wave_label}];'
        f'[{video_label}][{wave_label}]overlay=x={x}:y={y}:shortest=1:format=auto[{out_label}]'
    )


def _rms_buckets_from_s16le(raw: bytes, sample_rate: int, buckets_per_sec: int) -> List[float]:
    if not raw or sample_rate <= 0 or buckets_per_sec <= 0:
        return []
    even_len = len(raw) - (len(raw) % 2)
    if even_len <= 0:
        return []
    samples = array.array('h')
    samples.frombytes(raw[:even_len])
    step = max(1, sample_rate // buckets_per_sec)
    out: List[float] = []
    n = len(samples)
    for start in range(0, n, step):
        end = min(n, start + step)
        chunk = samples[start:end]
        if not chunk:
            continue
        stride = 1 if len(chunk) <= 128 else len(chunk) // 64
        acc = 0.0
        cnt = 0
        for val in chunk[::stride]:
            fv = val / 32768.0
            acc += fv * fv
            cnt += 1
        out.append(math.sqrt(acc / cnt) if cnt else 0.0)
    return out


def _read_single_envelope(path: Path, buckets_per_sec: int) -> Tuple[List[float], float]:
    """Fast PCM wave path with bounded FFmpeg s16le fallback for compressed audio."""
    if not path.is_file():
        return [], 0.0
    if path.suffix.lower() == '.wav':
        try:
            with wave.open(str(path), 'rb') as wf:
                sr = wf.getframerate()
                ch = wf.getnchannels()
                sw = wf.getsampwidth()
                nframes = wf.getnframes()
                if sw == 2 and sr > 0 and ch > 0 and nframes > 0:
                    dur = nframes / float(sr)
                    step = max(1, sr // buckets_per_sec)
                    out: List[float] = []
                    while True:
                        frames = wf.readframes(step)
                        if not frames:
                            break
                        samples = array.array('h')
                        samples.frombytes(frames[: len(frames) - (len(frames) % 2)])
                        if ch > 1:
                            samples = samples[::ch]
                        if not samples:
                            continue
                        stride = 1 if len(samples) <= 128 else len(samples) // 64
                        acc = 0.0
                        cnt = 0
                        for val in samples[::stride]:
                            fv = val / 32768.0
                            acc += fv * fv
                            cnt += 1
                        out.append(math.sqrt(acc / cnt) if cnt else 0.0)
                    return out, dur
        except (wave.Error, OSError, EOFError) as exc:
            logger.debug('WAV fast envelope fallback for %s: %s', path, exc)

    try:
        from .runtime_diagnostics import require_executable
        ff = require_executable('ffmpeg')
        probe_sr = 2000
        proc = subprocess.run(
            [
                ff, '-hide_banner', '-nostdin', '-nostats', '-v', 'error',
                '-i', str(path), '-vn', '-ac', '1', '-ar', str(probe_sr),
                '-f', 's16le', 'pipe:1',
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            timeout=20,
            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
        )
        if proc.returncode != 0 or not proc.stdout:
            return [], 0.0
        n_samples = len(proc.stdout) // 2
        dur = n_samples / float(probe_sr)
        return _rms_buckets_from_s16le(proc.stdout, probe_sr, buckets_per_sec), dur
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as exc:
        logger.debug('FFmpeg envelope extraction failed for %s: %s', path, exc)
        return [], 0.0


def extract_waveform_envelope(
    audio_paths: Sequence[str | Path] | str | Path,
    *,
    buckets_per_sec: int = 24,
    max_buckets: int = 12000,
) -> Tuple[List[float], float]:
    """Extract normalized RMS amplitude envelope (0.0..1.0) across one or more audio files."""
    if isinstance(audio_paths, (str, Path)):
        paths: List[Path] = [Path(audio_paths)]
    else:
        paths = [Path(p) for p in audio_paths if p]
    if not paths:
        return [], 0.0

    combined: List[float] = []
    total_dur = 0.0
    for p in paths:
        env, dur = _read_single_envelope(p, max(4, int(buckets_per_sec)))
        combined.extend(env)
        total_dur += dur
        if len(combined) > max_buckets * 2:
            combined = [
                max(combined[i:i + 2]) for i in range(0, len(combined), 2)
            ]

    if not combined:
        return [], total_dur
    if len(combined) > max_buckets:
        ratio = len(combined) / float(max_buckets)
        downsampled: List[float] = []
        for i in range(max_buckets):
            s = int(i * ratio)
            e = max(s + 1, int((i + 1) * ratio))
            downsampled.append(max(combined[s:e]))
        combined = downsampled

    peak = max(combined)
    if peak > 1e-6:
        combined = [min(1.0, math.sqrt(max(0.0, v) / peak)) for v in combined]
    else:
        combined = [0.0 for _ in combined]
    return combined, total_dur
