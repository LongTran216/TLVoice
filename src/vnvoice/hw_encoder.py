"""Probed hardware FFmpeg encoder selection with safe CPU software fallback."""
from __future__ import annotations

import logging
import subprocess
from functools import lru_cache
from typing import List, Optional, Tuple

logger = logging.getLogger(__name__)

_HW_CANDIDATES = {
    'h264': ('h264_nvenc', 'h264_qsv', 'h264_amf'),
    'hevc': ('hevc_nvenc', 'hevc_qsv', 'hevc_amf'),
}


@lru_cache(maxsize=8)
def probe_working_hw_encoder(codec: str, ffmpeg_bin: str = 'ffmpeg') -> Optional[str]:
    """Return the first GPU encoder that passes a real 1-frame null encode, else None."""
    candidates = _HW_CANDIDATES.get(codec, ())
    if not candidates or not ffmpeg_bin:
        return None
    try:
        listed = subprocess.run(
            [ffmpeg_bin, '-hide_banner', '-nostdin', '-encoders'],
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            timeout=8,
            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
        )
        if listed.returncode != 0:
            return None
        available_text = listed.stdout or ''
    except (OSError, subprocess.SubprocessError) as exc:
        logger.debug('Cannot list FFmpeg encoders: %s', exc)
        return None

    for enc in candidates:
        if enc not in available_text:
            continue
        try:
            test = subprocess.run(
                [
                    ffmpeg_bin, '-hide_banner', '-nostdin', '-v', 'error',
                    '-f', 'lavfi', '-i', 'color=c=black:s=256x256:d=0.1:r=10',
                    '-frames:v', '1', '-c:v', enc, '-pix_fmt', 'yuv420p',
                    '-f', 'null', '-',
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=10,
                creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
            )
            if test.returncode == 0:
                logger.info('Verified working hardware encoder: %s', enc)
                return enc
        except (OSError, subprocess.SubprocessError) as exc:
            logger.debug('Hardware encoder probe failed for %s: %s', enc, exc)
    return None


def resolve_video_encoder_args(
    codec: str,
    *,
    preset: str = 'medium',
    crf: int = 25,
    fps: int = 24,
    threads: int = 2,
    video_kbps: Optional[int] = None,
    hw_accel: bool = False,
    ffmpeg_bin: str = 'ffmpeg',
) -> Tuple[List[str], str]:
    """Return (ffmpeg_video_args, chosen_encoder_name) with automatic CPU fallback."""
    if hw_accel:
        hw_enc = probe_working_hw_encoder(codec, ffmpeg_bin)
        if hw_enc:
            gop = str(max(10, int(fps) * 2))
            if 'nvenc' in hw_enc:
                args = ['-c:v', hw_enc, '-preset', 'p4' if preset == 'medium' else ('p2' if preset == 'fast' else 'p6')]
                args += ['-b:v', f'{video_kbps}k'] if video_kbps is not None else ['-rc', 'vbr', '-cq', str(crf), '-b:v', '0']
            elif 'qsv' in hw_enc:
                args = ['-c:v', hw_enc, '-preset', preset if preset in ('fast', 'medium', 'slow') else 'medium']
                args += ['-b:v', f'{video_kbps}k'] if video_kbps is not None else ['-global_quality', str(crf)]
            else:  # amf
                args = ['-c:v', hw_enc, '-quality', 'balanced' if preset == 'medium' else ('speed' if preset == 'fast' else 'quality')]
                args += ['-b:v', f'{video_kbps}k'] if video_kbps is not None else ['-rc', 'cqp', '-qp_i', str(crf), '-qp_p', str(crf)]
            args += ['-g', gop, '-pix_fmt', 'yuv420p']
            if codec == 'hevc':
                args += ['-tag:v', 'hvc1']
            return args, hw_enc

    sw_enc = 'libx264' if codec == 'h264' else 'libx265'
    args = [
        '-c:v', sw_enc, '-preset', preset,
        *(['-b:v', f'{video_kbps}k'] if video_kbps is not None else ['-crf', str(crf)]),
        '-threads', str(threads), '-g', str(int(fps) * 2), '-bf', '0', '-pix_fmt', 'yuv420p',
    ]
    if codec == 'hevc':
        args += ['-x265-params', f'pools={threads}:frame-threads=1:log-level=error', '-tag:v', 'hvc1']
    return args, sw_enc
