"""One process-local RapidOCR reader lease; never share task result caches."""
from pathlib import Path
from .model_lease_policy import idle_seconds, windows_model_token
from threading import Timer, Lock
from time import monotonic
from .resource_runtime import MODEL_LOCK, memory_snapshot
from .media_integrity import source_signature
from .cache_eviction import fingerprint

TTL = 90
MIN_FREE = 5*2**30
_entry = None
_timer = None
_generation = 0
_reused = False
_deadline_ttl = TTL
_stats = dict(hits=0, loads=0, releases=0, load_seconds=0.)
_stats_lock = Lock()


def status():
    with _stats_lock:
        return dict(_stats, cached=_entry is not None, idle_ttl_seconds=_deadline_ttl if _entry is not None else 0)


def _count(key, amount=1):
    with _stats_lock:
        _stats[key] += amount


def identity(root, threads, factory):
    try:
        root = Path(root).resolve(strict=True)
        names = ('det.onnx', 'cls.onnx', 'rec.onnx')
        paths = [root/name for name in names]
        if (root/'dict.txt').is_file(): paths.append(root/'dict.txt')
        records=[]
        for p in paths:
            resolved=p.resolve(strict=True)
            token=windows_model_token(resolved)
            if token is None: return None
            records.append((source_signature(p), fingerprint(resolved), token))
        return (factory, str(root), tuple(records), threads)
    except (OSError, RuntimeError, ValueError, TypeError):
        return None


def release():
    global _entry, _timer, _generation, _reused, _deadline_ttl
    _generation += 1
    _reused = False
    _deadline_ttl = TTL
    if _entry is not None: _count('releases')
    _entry = None
    if _timer is not None:
        _timer.cancel(); _timer = None


def reclaim(force=False):
    global _deadline_ttl
    if _entry is not None:
        if force:
            release()
            return
        from .resource_runtime import _profile
        _deadline_ttl = idle_seconds(memory_snapshot(), _profile, reused=_reused)
        if not _deadline_ttl or monotonic()-_entry[2] >= _deadline_ttl:
            release()


def _schedule_expiry(delay=None):
    global _timer, _generation
    _generation += 1
    generation = _generation
    if _timer is not None: _timer.cancel()
    def expire():
        global _timer
        with MODEL_LOCK:
            if generation != _generation: return
            _timer = None
            reclaim()
            if _entry is not None:
                _schedule_expiry(max(.1, _deadline_ttl - (monotonic()-_entry[2]) + .1))
    _timer = Timer(_deadline_ttl+.1 if delay is None else delay, expire)
    _timer.daemon = True; _timer.start()


def touch():
    global _entry
    if _entry is None: return
    _entry = (_entry[0], _entry[1], monotonic())
    if _timer is None: _schedule_expiry()


def acquire(root, threads, factory):
    """Caller holds MODEL_LOCK for the entire use of the returned reader."""
    global _entry, _reused, _deadline_ttl
    from .resource_runtime import invalidate_failed_model_cache
    invalidate_failed_model_cache('rapid_model_cache', release)
    reclaim()
    key = identity(root, threads, factory)
    if key is not None and _entry is not None and _entry[0] == key:
        reader = _entry[1]; _count('hits'); _reused=True; touch(); reclaim(); return reader
    release()
    from .resource_runtime import protect_model_load, _profile
    protect_model_load()
    started = monotonic()
    reader = factory(root, threads)
    _count('loads')
    _count('load_seconds', monotonic()-started)
    if key is not None and identity(root, threads, factory) != key:
        raise RuntimeError('Model OCR đã thay đổi trong khi nạp; hãy thử lại.')
    mem = memory_snapshot()
    _deadline_ttl = idle_seconds(mem, _profile)
    if key is not None and _deadline_ttl:
        _entry = (key, reader, monotonic()); touch()
    return reader
