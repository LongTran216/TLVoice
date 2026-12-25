"""VNVoice 12.6.2: explicit model installation and reproducible CPU media benchmark.
No network access unless the user invokes 'install'. No model inference is claimed.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time

from . import model_manager


def _root(value):
    return Path(value).expanduser().resolve() if value else model_manager.app_root()


def _file_info(path: Path):
    return {"path": str(path), "exists": path.is_file(), "bytes": path.stat().st_size if path.is_file() else 0}


def inspect(root=None):
    base = _root(root)
    whisper = model_manager.inventory(base)
    vieneu = base / 'models' / 'vieneu'
    speaker = base / 'models' / 'speaker'
    return {"root": str(base), "whisper": whisper,
            "vieneu": {"directory": str(vieneu), "exists": vieneu.is_dir(),
                       "files": sum(1 for p in vieneu.rglob('*') if p.is_file()) if vieneu.is_dir() else 0,
                       "validated": False},
            "speaker": {"directory": str(speaker), "exists": speaker.is_dir(),
                        "validated": False},
            "tools": {name: shutil.which(name) for name in ('ffmpeg','ffprobe')},
            "note": "File inventory only. VieNeu and speaker inference requires runtime smoke testing."}


def install_whisper(name, root=None):
    return model_manager.download_whisper(name, _root(root), allow_network=True)


def install_hf(repo, target, *, revision=None):
    """Download only an explicitly supplied repository, without executing remote code."""
    if not repo or '/' not in repo or repo.startswith('/') or '..' in repo:
        raise ValueError('Specify an exact Hugging Face org/repository identifier')
    target = Path(target).expanduser().resolve()
    target.mkdir(parents=True, exist_ok=True)
    from huggingface_hub import snapshot_download
    snapshot_download(repo_id=repo, revision=revision, local_dir=str(target),
                      local_dir_use_symlinks=False)
    return {"repository": repo, "revision": revision, "target": str(target),
            "validated": False, "note": "Download completed; inference compatibility not verified"}


def benchmark(root=None, seconds=3, size='640x360'):
    """Generate a synthetic clip using FFmpeg and measure encoding wall-clock speed."""
    if not (1 <= seconds <= 30):
        raise ValueError('seconds must be between 1 and 30')
    if size not in ('640x360','1280x720','1920x1080'):
        raise ValueError('unsupported size')
    ffmpeg = shutil.which('ffmpeg')
    if not ffmpeg:
        raise RuntimeError('FFmpeg not found in PATH')
    with tempfile.TemporaryDirectory(prefix='vnvoice_bench_') as folder:
        output = Path(folder) / 'benchmark.mp4'
        cmd = [ffmpeg, '-hide_banner','-loglevel','error','-nostdin','-y',
               '-f','lavfi','-i',f'testsrc2=size={size}:rate=24',
               '-t',str(seconds),'-an','-c:v','libx264','-preset','veryfast',
               '-threads','2','-pix_fmt','yuv420p',str(output)]
        start = time.perf_counter()
        completed = subprocess.run(cmd, capture_output=True, text=True, timeout=180, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        elapsed = time.perf_counter() - start
        if completed.returncode or not output.is_file() or output.stat().st_size == 0:
            raise RuntimeError('FFmpeg benchmark failed: ' + completed.stderr[-1000:])
        return {"test":"synthetic_ffmpeg_h264_cpu", "resolution":size,"duration_seconds":seconds,
                "wall_seconds":round(elapsed,3),"throughput_fps":round(seconds*24/elapsed,2),
                "realtime_factor":round(elapsed/seconds,3),"output_bytes":output.stat().st_size,
                "ffmpeg":ffmpeg,"threads":2,
                "note":"Synthetic encode only; not TTS, Whisper, or real video quality benchmark"}


def main(argv=None):
    p = argparse.ArgumentParser(description='VNVoice 12.6.2 model setup and CPU benchmark')
    p.add_argument('--root', help='Application root containing models/ (default: project root)')
    sub = p.add_subparsers(dest='command', required=True)
    sub.add_parser('check', help='Inspect local models without network access')
    w = sub.add_parser('install-whisper', help='Download a Whisper model (network required)')
    w.add_argument('model', choices=model_manager.WHISPER_MODELS)
    h = sub.add_parser('install-hf', help='Download an explicitly chosen VieNeu/speaker repository')
    h.add_argument('repository'); h.add_argument('--revision'); h.add_argument('--kind', choices=['vieneu','speaker'], required=True)
    b = sub.add_parser('benchmark', help='Measure synthetic FFmpeg CPU encoding speed')
    b.add_argument('--seconds',type=int,default=3)
    b.add_argument('--size',choices=['640x360','1280x720','1920x1080'],default='640x360')
    args = p.parse_args(argv)
    try:
        if args.command == 'check': result = inspect(args.root)
        elif args.command == 'install-whisper': result = install_whisper(args.model,args.root)
        elif args.command == 'install-hf':
            result = install_hf(args.repository,_root(args.root)/'models'/args.kind,revision=args.revision)
        else: result = benchmark(args.root,args.seconds,args.size)
        print(json.dumps(result,ensure_ascii=False,indent=2))
        return 0
    except (OSError, RuntimeError, ValueError, ImportError, subprocess.TimeoutExpired) as exc:
        print(json.dumps({'error':str(exc),'command':args.command},ensure_ascii=False),file=__import__('sys').stderr)
        return 1

if __name__ == '__main__':
    raise SystemExit(main())
