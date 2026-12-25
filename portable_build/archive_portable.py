"""Publish a verified ZIP64 candidate without overwriting a previous good build on failure."""
import os
import sys
import tempfile
import zipfile
from pathlib import Path


def inventory(root):
    result = {}
    for path in sorted(root.rglob('*')):
        resolved = path.resolve(strict=True)
        if not resolved.is_relative_to(root) or (path.is_dir() and resolved != path):
            raise ValueError(f'Unsafe bundle link: {path}')
        stat = path.stat()
        if path.is_dir():
            result[path] = None
        elif path.is_file():
            result[path] = (stat.st_size, stat.st_mtime_ns, stat.st_ino)
        else:
            raise ValueError(f'Unsupported entry: {path}')
    return result


def publish(source, target):
    root = Path(source).resolve(strict=True)
    dest = Path(target).absolute()
    if not root.is_dir() or dest.resolve().is_relative_to(root) or dest.is_symlink():
        raise ValueError('Archive must be outside the bundle')
    entries = inventory(root)
    if not any(entries.values()):
        raise ValueError('Empty bundle')
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        staged = Path(tmp) / 'candidate.zip'
        with zipfile.ZipFile(staged, 'w', zipfile.ZIP_DEFLATED, allowZip64=True,
                             compresslevel=1, strict_timestamps=False) as z:
            for path in entries:
                z.write(path, path.relative_to(root.parent))
        with zipfile.ZipFile(staged) as z:
            if len(z.infolist()) != len(entries) or z.testzip() is not None:
                raise zipfile.BadZipFile('Candidate verification failed')
        if inventory(root) != entries:
            raise RuntimeError('Bundle changed during packaging')
        os.replace(staged, dest)
    print('ZIP verified:', dest, dest.stat().st_size)


if __name__ == '__main__':
    publish(*sys.argv[1:])
