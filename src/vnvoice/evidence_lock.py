"""Bounded, cancellable process-shared locks for evidence cache misses.

Lock files are never deleted: deleting a locked inode would break exclusion.
Always acquire after the process-local model lease.
"""
import errno
import time
from contextlib import contextmanager
from .production_runtime import ProjectLock
from .decoded_audio_cache import check
from .cache_eviction import linked


@contextmanager
def evidence_lock(root, key, cancel=None, *, timeout=600):
    check(cancel)
    directory = root / '.locks'
    try:
        path = directory / (key[:2] + '.lock')
        available = not linked(path)
        if available:
            directory.mkdir(parents=True, exist_ok=True)
            available = not linked(path)
    except OSError:
        available = False
    if not available:
        yield False
        return
    lock = ProjectLock(path)
    deadline = time.monotonic() + timeout
    while True:
        check(cancel)
        try:
            lock.acquire()
            break
        except RuntimeError as exc:
            cause = exc.__cause__
            if not isinstance(cause, OSError) or cause.errno not in (errno.EACCES, errno.EAGAIN, errno.EDEADLK):
                yield False
                return
            if time.monotonic() >= deadline:
                # Optional cache: compute without publishing on timeout.
                yield False
                return
            time.sleep(.1)
        except OSError:
            yield False
            return
    try:
        check(cancel)
        yield True
    finally:
        lock.release()
