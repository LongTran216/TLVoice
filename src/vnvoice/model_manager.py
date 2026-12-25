"""Offline model registry and explicit, opt-in Whisper downloader.
No network I/O during import, discovery, diagnostics or GUI startup.
"""
from __future__ import annotations
from dataclasses import dataclass, asdict
from pathlib import Path
import json
import os
import sys
import threading
import time

_DOWNLOAD_LOCK = threading.Lock()
_ACTIVE_DOWNLOADS: set[str] = set()

WHISPER_MODELS = ('tiny','base','small','medium','large-v3-turbo','large-v3')


def app_root() -> Path:
    return Path(os.environ.get('VNVOICE_PORTABLE_ROOT') or Path(__file__).resolve().parents[2]).resolve()


def model_path(name: str, root=None) -> Path:
    if name not in WHISPER_MODELS:
        raise ValueError('Unsupported Whisper model: ' + str(name))
    return (Path(root).resolve() if root else app_root()) / 'models' / 'whisper' / name


MODEL_HINTS = {
    'tiny': 'Nhẹ nhất; ưu tiên tốc độ.', 'base': 'Nhẹ; phù hợp lời thoại rõ.',
    'small': 'Cân bằng tốc độ và tài nguyên CPU.', 'medium': 'Nhận dạng chuyên sâu; cần thêm RAM.',
    'large-v3-turbo': 'Turbo; cần đủ RAM, tốc độ phụ thuộc CPU.',
    'large-v3': 'Model lớn; cần nhiều tài nguyên.',
}


def inspect_model(name: str, root=None) -> dict:
    path = model_path(name, root)
    files = ('model.bin', 'config.json', 'tokenizer.json')
    missing = []
    errors = []
    for filename in files:
        candidate = path / filename
        try:
            if not candidate.is_file() or candidate.stat().st_size == 0:
                missing.append(filename)
        except OSError:
            missing.append(filename)
            errors.append(filename)
    size = 0
    # One disappearing or inaccessible file must not crash the settings page.
    try:
        for directory, dirs, names in os.walk(path, followlinks=False, onerror=lambda exc: errors.append('scan') if not isinstance(exc, FileNotFoundError) or exc.filename != str(path) else None):
            for filename in names:
                candidate = Path(directory) / filename
                try:
                    if not candidate.is_symlink() and candidate.is_file():
                        size += candidate.stat().st_size
                except OSError:
                    errors.append('scan')
    except OSError:
        errors.append('scan')
    ready = not missing
    state = 'unverified' if ready else 'partial' if size else 'missing'
    if errors:
        state = 'scan_error'
    return {'name': name, 'path': str(path), 'ready': ready, 'missing': missing,
            'bytes': size, 'state': state, 'scan_complete': not errors}


def inventory_summary(items):
    """Logical bytes in the Whisper directories, not physical disk usage."""
    return {'ready': sum(bool(item['ready']) for item in items), 'total': len(items),
            'bytes': sum(item['bytes'] for item in items),
            'scan_complete': all(item.get('scan_complete', False) for item in items)}


def model_display(item):
    labels = {'unverified': 'Đủ file', 'partial': 'Thiếu file',
              'missing': 'Chưa cài', 'scan_error': 'Quét chưa đủ'}
    state = item['state']
    hint = MODEL_HINTS[item['name']] + '\n' + item['path']
    hint += '\n' + ('Thiếu: ' + ', '.join(item['missing']) if item['missing'] else 'Đủ file; chưa thử suy luận.')
    if not item['scan_complete']:
        hint += '\nDung lượng chỉ là số liệu một phần; quét lại khi tải hoàn tất.'
    return labels[state], hint


def inventory(root=None) -> list[dict]:
    return [inspect_model(name, root) for name in WHISPER_MODELS]


def download_whisper(name: str, root=None, *, allow_network=False) -> dict:
    """Explicit download; reject concurrent writes to the same destination.

    This function never starts a network request unless allow_network is True.
    File-size based progress is informational, not an estimated completion percent.
    """
    if not allow_network:
        raise PermissionError('Explicit allow_network=True required for model downloads')
    target = model_path(name, root)
    key = str(target.resolve())
    with _DOWNLOAD_LOCK:
        if key in _ACTIVE_DOWNLOADS:
            raise RuntimeError(f'Model download already running: {name}')
        _ACTIVE_DOWNLOADS.add(key)
    try:
        if inspect_model(name, root)['ready']:
            return inspect_model(name, root)
        target.mkdir(parents=True, exist_ok=True)
        from faster_whisper.utils import download_model
        download_model(name, output_dir=str(target), local_files_only=False)
        info = inspect_model(name, root)
        if not info['ready']:
            raise RuntimeError('Incomplete model download: ' + ', '.join(info['missing']))
        return info
    finally:
        with _DOWNLOAD_LOCK:
            _ACTIVE_DOWNLOADS.discard(key)


def download_status(name: str, root=None) -> dict:
    """Local-only download telemetry. Total size is intentionally unknown."""
    info = inspect_model(name, root)
    with _DOWNLOAD_LOCK:
        active = str(model_path(name, root).resolve()) in _ACTIVE_DOWNLOADS
    return {**info, 'downloading': active, 'total_bytes': None, 'percent': None}


def diagnostic(root=None) -> dict:
    import importlib.util
    import shutil
    base = Path(root).resolve() if root else app_root()
    def installed(name):
        try: return importlib.util.find_spec(name) is not None
        except (ImportError, ValueError, ModuleNotFoundError): return False
    tools = {}
    for name in ('ffmpeg','ffprobe'):
        exe = name + ('.exe' if os.name == 'nt' else '')
        candidates = [base.parent / 'tools' / 'ffmpeg' / 'bin' / exe, base / 'tools' / 'ffmpeg' / 'bin' / exe]
        tools[name] = shutil.which(name) or next((str(p) for p in candidates if p.is_file()), None)
    return {'root': str(base), 'python': sys.executable, 'tools': tools,
            'libraries': {name: installed(name) for name in ('faster_whisper','vieneu','sherpa_onnx','PySide6')},
            'whisper': inventory(base), 'speaker_model': str(base / 'models' / 'sherpa_onnx')}


def write_diagnostic(path, root=None):
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(diagnostic(root), ensure_ascii=False, indent=2), encoding='utf-8')
    return target
