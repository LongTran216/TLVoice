"""Offline, read-only media inspection and workflow recommendations.

Never downloads models, mutates media, or assumes subtitle visibility from metadata.
"""
from __future__ import annotations
import argparse
import json
import math
import shutil
import subprocess
from pathlib import Path


def inspect_media(path, *, ffprobe=None, timeout=30):
    source = Path(path).expanduser().resolve()
    if not source.is_file():
        raise FileNotFoundError(str(source))
    probe = ffprobe or shutil.which('ffprobe')
    if not probe:
        raise RuntimeError('FFprobe not found; install FFmpeg or provide --ffprobe')
    cmd = [str(probe), '-v', 'error', '-show_format', '-show_streams', '-of', 'json', str(source)]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8',
                                errors='replace', timeout=timeout, check=False, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError('FFprobe timed out') from exc
    if result.returncode:
        raise RuntimeError('FFprobe failed: ' + result.stderr[-1000:])
    try:
        meta = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise RuntimeError('FFprobe returned invalid JSON') from exc
    streams = meta.get('streams', [])
    video = [s for s in streams if s.get('codec_type') == 'video']
    audio = [s for s in streams if s.get('codec_type') == 'audio']
    subs = [s for s in streams if s.get('codec_type') == 'subtitle']
    fmt = meta.get('format') or {}
    try:
        duration = float(fmt.get('duration') or 0)
        if not math.isfinite(duration) or duration < 0:
            duration = 0.0
    except (TypeError, ValueError, OverflowError):
        duration = 0.0
    suggestions = []
    if video:
        suggestions.append({'workflow': 'video_preview', 'reason': 'Video stream detected'})
    if audio:
        suggestions.append({'workflow': 'transcription', 'reason': 'Audio stream detected; ASR model required'})
    if subs:
        suggestions.append({'workflow': 'subtitle_extract', 'reason': 'Embedded subtitle stream detected'})
    if video and not subs:
        suggestions.append({'workflow': 'hard_subtitle_check', 'reason': 'Hard subtitles cannot be inferred from stream metadata; inspect video preview and manually select region'})
    if video and not audio:
        suggestions.append({'workflow': 'silent_video', 'reason': 'No audio stream; ASR cannot transcribe this source'})
    return {'source': str(source), 'bytes': source.stat().st_size,
            'duration_seconds': duration,
            'video_streams': [{'codec': s.get('codec_name'), 'width': s.get('width'), 'height': s.get('height')} for s in video],
            'audio_streams': [{'codec': s.get('codec_name'), 'channels': s.get('channels'), 'sample_rate': s.get('sample_rate')} for s in audio],
            'subtitle_streams': [{'codec': s.get('codec_name'), 'language': (s.get('tags') or {}).get('language')} for s in subs],
            'suggestions': suggestions, 'hard_subtitles': 'unknown', 'scope': 'Read-only container metadata inspection'}


def main(argv=None):
    parser = argparse.ArgumentParser(description='Offline media metadata and workflow inspection')
    parser.add_argument('media', type=Path)
    parser.add_argument('--ffprobe')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args(argv)
    try:
        report = inspect_media(args.media, ffprobe=args.ffprobe)
        content = json.dumps(report, ensure_ascii=False, indent=2)
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(content, encoding='utf-8')
        print(content)
        return 0
    except (OSError, RuntimeError) as exc:
        parser.exit(2, f'ERROR: {exc}\n')

if __name__ == '__main__':
    raise SystemExit(main())
