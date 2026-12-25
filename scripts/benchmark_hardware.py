"""Standardized lightweight benchmark for VNVoice (RAM, FFmpeg slideshow xfade vs fade_black).

Usage:
    python scripts/benchmark_hardware.py --out reports/local_benchmarks/baseline.json
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

from vnvoice import __version__
from vnvoice.slideshow_engine import ffmpeg_supports_xfade, render_slideshow_video


def _rss_mb() -> float | None:
    try:
        import psutil
        return round(psutil.Process().memory_info().rss / (1024 * 1024), 2)
    except Exception:
        return None


def main() -> int:
    parser = argparse.ArgumentParser(description='Benchmark VNVoice slideshow & runtime environment.')
    parser.add_argument('--out', default='reports/local_benchmarks/baseline.json')
    parser.add_argument('--images', type=int, default=4)
    parser.add_argument('--duration-per-image', type=float, default=2.0)
    args = parser.parse_args()

    result: dict = {
        'version': __version__,
        'platform': platform.platform(),
        'python': platform.python_version(),
        'xfade_supported': ffmpeg_supports_xfade(),
        'rss_start_mb': _rss_mb(),
        'runs': {},
    }

    with tempfile.TemporaryDirectory(prefix='vnvoice-bench-') as tmp:
        root = Path(tmp)
        img_paths = []
        colors = ['navy', 'darkred', 'darkgreen', 'teal', 'indigo', 'maroon']
        for i in range(max(2, min(args.images, 12))):
            p = root / f'slide_{i+1:02d}.png'
            subprocess.run(
                ['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', f'color=c={colors[i % len(colors)]}:s=1280x720', '-frames:v', '1', str(p)],
                check=True, timeout=30,
            )
            img_paths.append(p)
        total = len(img_paths) * args.duration_per_image
        manifest = root / 'manifest.json'
        manifest.write_text(json.dumps({
            'transition_seconds': 0.35,
            'images': [
                {'image': p.name, 'start': round(i * args.duration_per_image, 3), 'end': round((i + 1) * args.duration_per_image, 3)}
                for i, p in enumerate(img_paths)
            ],
        }), encoding='utf-8')

        for style in ('fade_black', 'auto'):
            out_mp4 = root / f'out_{style}.mp4'
            t0 = time.perf_counter()
            _, used_mode = render_slideshow_video(
                manifest, out_mp4, total,
                width=1280, height=720, fps=25, fit='contain',
                transition_style=style, threads=2,
            )
            elapsed = round(time.perf_counter() - t0, 3)
            result['runs'][style] = {
                'used_mode': used_mode,
                'elapsed_seconds': elapsed,
                'rtf': round(elapsed / total, 3),
                'output_bytes': out_mp4.stat().st_size,
            }

    result['rss_end_mb'] = _rss_mb()
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
