"""Shared same-directory atomic file publication; callers own schema and locking.

Atomic replacement protects readers from partial files, not concurrent
read-modify-write transactions. Durable writes fsync file data before replace;
this does not promise directory metadata durability across power loss.
"""
from contextlib import nullcontext
import json
import os
from pathlib import Path
import tempfile
import time


def _publish(path, writer, *, binary=False, encoding='utf-8', newline=None,
             create_parent=False, durable=False, replace_lock=None):
    target = Path(path)
    if create_parent:
        target.parent.mkdir(parents=True, exist_ok=True)
    # Short independent names avoid collisions and long target-name prefixes.
    fd, name = tempfile.mkstemp(prefix='.vnvoice-', suffix='.tmp', dir=target.parent)
    try:
        options = {} if binary else {'encoding': encoding, 'newline': newline}
        with os.fdopen(fd, 'wb' if binary else 'w', **options) as stream:
            writer(stream)
            if durable:
                stream.flush()
                os.fsync(stream.fileno())
        with replace_lock if replace_lock is not None else nullcontext():
            for attempt in range(8):
                try:
                    os.replace(name, target)
                    break
                except PermissionError as exc:
                    if getattr(exc, 'winerror', None) not in (5, 32, 33) or attempt == 7:
                        raise
                    time.sleep(.02 * (attempt + 1))
    finally:
        # Cleanup must never hide the original write/replace error.
        try:
            Path(name).unlink(missing_ok=True)
        except OSError:
            pass
    return target


def write_json(path, value, *, indent=None, allow_nan=False, create_parent=False,
               durable=False, replace_lock=None, ensure_ascii=False):
    return _publish(path, lambda stream: json.dump(value, stream, ensure_ascii=ensure_ascii,
                    indent=indent, allow_nan=allow_nan), create_parent=create_parent,
                    durable=durable, replace_lock=replace_lock)


def write_bytes(path, raw, *, create_parent=False, durable=False):
    return _publish(path, lambda stream: stream.write(raw), binary=True,
                    create_parent=create_parent, durable=durable)


def write_text(path, text, *, encoding='utf-8', newline=None, create_parent=False,
               durable=False):
    return _publish(path, lambda stream: stream.write(text), encoding=encoding,
                    newline=newline, create_parent=create_parent, durable=durable)
