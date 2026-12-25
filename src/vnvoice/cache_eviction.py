"""Shared best-effort eviction guard for disposable evidence caches.

Never follow symlink directories or delete files changed since enumeration.
This is not a cross-process lease: readers must tolerate cache misses.
"""
import stat
from pathlib import Path


def linked(path):
    """Reject symlinks and Windows reparse points, including Python 3.11 junctions.

    Missing components are allowed for inventory; access errors propagate.
    This is a best-effort guard, not an atomic filesystem sandbox.
    """
    path = Path(path).absolute()
    for part in (path, *path.parents):
        try:
            info = part.lstat()
        except FileNotFoundError:
            continue
        if (stat.S_ISLNK(info.st_mode) or
                getattr(info, 'st_file_attributes', 0) & getattr(stat, 'FILE_ATTRIBUTE_REPARSE_POINT', 1024)):
            return True
    return False


def fingerprint(path):
    s = Path(path).lstat()
    if not stat.S_ISREG(s.st_mode):
        raise ValueError('Not a regular cache file')
    return (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns)


def safe_evict(root, path, expected):
    root, path = Path(root), Path(path)
    try:
        relative = path.relative_to(root)
        if not relative.parts or '..' in relative.parts:
            return False
        if linked(path):
            return False
        # Check every directory from the cache root to the leaf.
        for parent in (root, *[root.joinpath(*relative.parts[:i]) for i in range(1, len(relative.parts))]):
            if parent.is_symlink() or not parent.is_dir():
                return False
        if fingerprint(path) != expected:
            return False
        path.unlink()
        return True
    except (OSError, ValueError):
        return False
