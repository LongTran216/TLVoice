"""Safe batch media preflight; metadata only, never modifies input files."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
from .smart_media_inspector import inspect_media

SUPPORTED = frozenset({'.mp4','.mkv','.mov','.avi','.webm','.mp3','.wav','.flac','.m4a','.aac','.ogg'})

def scan_sources(root, *, recursive=False, max_files=1000):
    root = Path(root).expanduser().resolve()
    if not 1 <= max_files <= 100000:
        raise ValueError('max_files must be between 1 and 100000')
    if root.is_file():
        return [root] if root.suffix.lower() in SUPPORTED else []
    if not root.is_dir():
        raise FileNotFoundError(str(root))
    iterator = root.rglob('*') if recursive else root.iterdir()
    result = []
    for path in iterator:
        if path.is_symlink():
            continue
        if path.is_file() and path.suffix.lower() in SUPPORTED:
            result.append(path)
            if len(result) > max_files:
                raise ValueError(f'More than {max_files} media files; narrow the selection')
    return sorted(result, key=lambda p: str(p).casefold())

def audit_media(root, *, recursive=False, max_files=1000, ffprobe=None, timeout=30):
    sources = scan_sources(root, recursive=recursive, max_files=max_files)
    results = []
    for source in sources:
        try:
            info = inspect_media(source, ffprobe=ffprobe, timeout=timeout)
            results.append({'path': str(source), 'status': 'ok', 'metadata': info})
        except (OSError, RuntimeError, ValueError) as exc:
            results.append({'path': str(source), 'status': 'error', 'error': str(exc)[:1000]})
    return {'scanned': len(results), 'ok': sum(x['status']=='ok' for x in results),
            'errors': sum(x['status']=='error' for x in results), 'files': results}

def main(argv=None):
    parser = argparse.ArgumentParser(description='VNVoice batch offline media preflight')
    parser.add_argument('source', type=Path)
    parser.add_argument('--recursive', action='store_true')
    parser.add_argument('--max-files', type=int, default=1000)
    parser.add_argument('--ffprobe')
    parser.add_argument('--timeout', type=float, default=30)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args(argv)
    try:
        report = audit_media(args.source, recursive=args.recursive, max_files=args.max_files,
                             ffprobe=args.ffprobe, timeout=args.timeout)
        payload = json.dumps(report, ensure_ascii=False, indent=2)
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            tmp = args.output.with_name(args.output.name + '.tmp')
            tmp.write_text(payload, encoding='utf-8')
            tmp.replace(args.output)
        print(payload)
        return 1 if report['errors'] else 0
    except (OSError, ValueError) as exc:
        parser.exit(2, f'ERROR: {exc}\n')

if __name__ == '__main__':
    raise SystemExit(main())
