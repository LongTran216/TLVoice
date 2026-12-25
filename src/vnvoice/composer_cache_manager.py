"""Scoped cache maintenance; never remove source files or active work directories."""
from pathlib import Path
from contextlib import contextmanager
import os
import re
import stat

GROUPS = {'.vnvoice-cycle-cache': {'.mp4', '.sha256'},
          '.vnvoice-chapter-cache': {'.wav', '.pcm', '.sha256'},
          '.vnvoice-loudness-cache': {'.json'},
          '.vnvoice-mux-cache': {'.mp4', '.sha256'}}
KEY = re.compile(r'[0-9a-f]{64}')

def redirected(path):
    try:
        info = path.lstat()
        return stat.S_ISLNK(info.st_mode) or bool(getattr(info, 'st_file_attributes', 0) & 0x400)
    except FileNotFoundError: return False


@contextmanager
def cache_lock(root):
    root = Path(root)
    if redirected(root):
        raise OSError('Cache redirect refused')
    root.mkdir(parents=True, exist_ok=True)
    path = root / '.lock'
    if redirected(path): raise OSError('Cache lock redirect refused')
    with path.open('a+b') as f:
        if os.fstat(f.fileno()).st_size == 0:
            f.write(b'0'); f.flush()
        f.seek(0)
        if os.name == 'nt':
            import msvcrt
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        try: yield
        finally:
            f.seek(0)
            if os.name == 'nt': msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
            else: fcntl.flock(f.fileno(), fcntl.LOCK_UN)


def maintain_cache(folder, clear=False, *, cancel=None, progress=None):
    folder = Path(folder).resolve(strict=True)
    if not folder.is_dir(): raise ValueError('Chọn thư mục xuất video')
    result = {}
    for name, extensions in GROUPS.items():
        root = folder / name
        stats = dict(files=0, bytes=0, removed=0, freed=0, skipped=False)
        result[name] = stats
        if not root.exists(): continue
        try:
            with cache_lock(root):
                for p in root.iterdir():
                    if cancel is not None and cancel.is_set(): raise InterruptedError('Đã dừng')
                    if redirected(p) or not p.is_file() or p.suffix not in extensions or not KEY.fullmatch(p.stem): continue
                    info = p.stat()
                    size = info.st_size
                    stats['files'] += 1; stats['bytes'] += size
                    if clear:
                        p.unlink(); stats['removed'] += 1
                        if info.st_nlink == 1: stats['freed'] += size
        except InterruptedError: raise
        except OSError: stats['skipped'] = True
    from .composer_resources import maintain_completed
    result["completed-workspaces"] = maintain_completed(folder, clear, cancel)
    return result
