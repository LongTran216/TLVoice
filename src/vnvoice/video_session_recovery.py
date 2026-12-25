"""Validated, bounded video-session recovery with one last-known-good backup."""
from __future__ import annotations
import json
import os
from pathlib import Path

MAX_BYTES = 32 * 1024 * 1024


def validate_snapshot(data):
    if not isinstance(data, dict) or type(data.get('schema')) is not int or data['schema'] != 1:
        raise ValueError('Unsupported video session schema')
    for key in ('video', 'narration', 'subtitle_path'):
        if not isinstance(data.get(key, ''), str):
            raise ValueError(f'Invalid {key}')
    rows = data.get('rows', [])
    if not isinstance(rows, list) or any(not isinstance(row, list) or len(row) != 5 or any(not isinstance(v, str) for v in row) for row in rows):
        raise ValueError('Invalid subtitle rows')
    if not any((data.get('video'), data.get('narration'), data.get('subtitle_path'), rows)):
        raise ValueError('Empty session')
    position = data.get('position_ms', 0)
    if type(position) is not int or not 0 <= position <= 2**63-1:
        raise ValueError('Invalid playback position')
    if type(data.get('dub_pronunciation', False)) is not bool:
        raise ValueError('Invalid dubbing pronunciation setting')
    if 'output_frame' in data and data['output_frame'] is not None:
        value=data['output_frame']
        if not isinstance(value,(tuple,list)) or tuple(value) not in ((720,1280),(1080,1920)):
            raise ValueError('Invalid output frame')
    if 'frame_fit' in data:
        from .output_frame import FRAME_FITS
        if data['frame_fit'] not in FRAME_FITS: raise ValueError('Invalid frame fit')
    if 'caption_font_size' in data and (type(data['caption_font_size']) is not int or not 16<=data['caption_font_size']<=120):
        raise ValueError('Invalid caption font size')
    ids = data.get('dialogue_ids')
    if ids is not None and (not isinstance(ids, list) or any(not isinstance(v, str) for v in ids)):
        raise ValueError('Invalid dialogue IDs')
    return data


def _read(path):
    with path.open('rb') as handle:
        raw = handle.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError('Session exceeds recovery size limit')
    return validate_snapshot(json.loads(raw)), raw


def backup_path(path):
    return path.with_suffix('.json.bak')


def load_snapshot(path):
    """Return data and whether the backup was used; never modify either file."""
    for candidate in (path, backup_path(path)):
        try:
            data, _ = _read(candidate)
            return data, candidate != path
        except (OSError, ValueError, TypeError, RecursionError):
            continue
    raise ValueError('No valid video session snapshot')


def _atomic_write(path, raw):
    from .atomic_storage import write_bytes
    write_bytes(path, raw, durable=True)


def save_snapshot(path, data):
    validate_snapshot(data)
    raw = json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(',', ':')).encode('utf-8')
    if len(raw) > MAX_BYTES:
        raise ValueError('Session exceeds recovery size limit')
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        old, old_raw = _read(path)
    except (OSError, ValueError, TypeError, RecursionError):
        old = None
    if old is not None:
        # Ignore the wall-clock timestamp when deciding whether data changed.
        if {k:v for k,v in old.items() if k != 'saved_at'} == {k:v for k,v in data.items() if k != 'saved_at'}:
            return False
        _atomic_write(backup_path(path), old_raw)
    _atomic_write(path, raw)
    return True
