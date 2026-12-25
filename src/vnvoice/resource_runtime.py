"""Conservative CPU budget and process-local model coordination."""
import os
import threading
import inspect
import logging
import time
import sys
from contextlib import contextmanager
from functools import wraps

MODEL_LOCK = threading.RLock()
_state_lock = threading.Lock()
_local = threading.local()
_active = 0
_waiting = 0
_metrics = dict(admissions=0, wait_seconds=0., active_seconds=0., pressure_rejections=0, pressure_recoveries=0)


def resource_status():
    with _state_lock:
        result = dict(_metrics, active_model_scopes=_active, waiting_model_scopes=_waiting)
    cache = sys.modules.get(__package__ + '.region_model_cache')
    if cache is not None:
        result['region_model_cache'] = cache.status()
    ocr_cache = sys.modules.get(__package__ + '.rapid_model_cache')
    if ocr_cache is not None:
        result['rapid_model_cache'] = ocr_cache.status()
    return result


def background_cpu_budget(limit=2):
    """Preview is best effort: leave CPU capacity for foreground model work."""
    with _state_lock:
        busy = bool(_active or _waiting)
    from .process_admission import foreground_busy
    return cpu_budget(min(limit, 1) if busy or foreground_busy() else limit)


def protect_model_load(*, recover=False):
    """Reject only critical measured pressure; unknown telemetry is not failure."""
    snapshot = memory_snapshot()
    if recover and snapshot is not None and snapshot['available'] < 512 * 1024**2:
        # Called at the outer admission boundary only; never release an in-use model.
        import gc
        gc.collect()
        snapshot = memory_snapshot()
        if snapshot is not None and snapshot['available'] >= 512 * 1024**2:
            with _state_lock: _metrics['pressure_recoveries'] += 1
    if snapshot is not None and snapshot['available'] < 512 * 1024**2:
        with _state_lock:
            _metrics['pressure_rejections'] += 1
        raise RuntimeError('RAM khả dụng dưới 512 MiB. Hãy giải phóng bộ nhớ rồi thử lại.')
    return snapshot


PROFILES = {'eco': .35, 'balanced': .50, 'performance': .80}
# Only these CPU/int8 Whisper paths may share the same idle lease.
WHISPER_TASKS = frozenset(('transcribe_video', 'recognize_region', 'recognize_cue_regions', 'recognize_timeline_regions', 'TTS review'))
OCR_TASKS = frozenset(('preview_ocr', 'extract_video_ocr', 'recognize_visual'))

def _has_loaded_tts():
    """Caller owns MODEL_LOCK; include private engines, without importing SDK/service."""
    idle = sys.modules.get(__package__ + ".tts_idle")
    if idle is not None and idle.has_ready():
        return True
    service = sys.modules.get(__package__ + ".service")
    engine = getattr(service, "engine", None)
    return engine is not None and bool(getattr(engine, "ready", False) or getattr(engine, "_tts", None) is not None)


def current_model_task():
    return getattr(_local, 'task', None)


def owns_outer_model_scope(task):
    return getattr(_local, 'depth', 0) == 1 and current_model_task() == task
_profile = 'balanced'
_worker_cpu_limit = None

def set_worker_cpu_limit(value):
    """Set once in a dedicated child; parent admission remains the upper bound."""
    global _worker_cpu_limit
    if value is not None and (type(value) is not int or value < 1):
        raise ValueError('Invalid worker CPU limit')
    _worker_cpu_limit = value

def worker_environment(threads, base=None):
    """Shared native-library thread hints, without mutating parent environment."""
    if type(threads) is not int or threads < 1:
        raise ValueError('Invalid worker CPU limit')
    env = dict(os.environ if base is None else base)
    env.update({key: str(threads) for key in ('OMP_NUM_THREADS', 'MKL_NUM_THREADS',
               'OPENBLAS_NUM_THREADS', 'NUMEXPR_NUM_THREADS', 'BLIS_NUM_THREADS')})
    env.update(TOKENIZERS_PARALLELISM='false', PYTHONUTF8='1', PYTHONIOENCODING='utf-8')
    return env


def set_performance_profile(value):
    global _profile
    if value not in PROFILES:
        raise ValueError('Invalid performance profile')
    _profile = value

_UNSET = object()

def cpu_budget(limit=8, *, snapshot=_UNSET):
    if snapshot is _UNSET:
        snapshot = memory_snapshot()
    return _budget_from_snapshot(limit, snapshot)


def _budget_from_snapshot(limit, snapshot):
    count = os.cpu_count() or 2
    try:
        count = min(count, len(os.sched_getaffinity(0)))
    except (AttributeError, OSError):
        if os.name == 'nt':
            try:
                import psutil
                affinity = psutil.Process().cpu_affinity()
                if affinity:
                    count = min(count, len(affinity))
            except Exception:
                pass  # optional platform telemetry
    budget = max(1, min(limit, max(1, count-1), int(count * PROFILES[_profile])))
    if snapshot is not None and type(snapshot.get('available')) is int and snapshot['available'] >= 0:
        available = snapshot['available'] / 2**30
        if available < 2:
            budget = 1
        elif available < 4:
            budget = min(budget, 2)
    if _worker_cpu_limit is not None:
        budget = min(budget, _worker_cpu_limit)
    # A task may shrink its CPU budget as memory pressure grows, but cannot
    # silently enlarge it after admission (including nested engine calls).
    ceiling = getattr(_local, 'cpu_ceiling', None)
    return min(budget, ceiling) if ceiling is not None else budget


@contextmanager
def task_cpu_ceiling(threads):
    """Keep admission ceiling across the complete GUI/API job and nested scopes."""
    if type(threads) is not int or threads < 1:
        raise ValueError('Invalid task CPU ceiling')
    previous = getattr(_local, 'cpu_ceiling', None)
    _local.cpu_ceiling = min(threads, previous) if previous is not None else threads
    try:
        yield
    finally:
        if previous is None:
            del _local.cpu_ceiling
        else:
            _local.cpu_ceiling = previous

def memory_snapshot():
    """Keep available RAM usable even when optional total/RSS telemetry is missing."""
    try:
        import psutil
    except ImportError:
        return None
    try:
        m = psutil.virtual_memory()
        raw_available = m.available
        if type(raw_available) is not int:
            return None
        available = raw_available
        if available < 0:
            return None
    except (OSError, psutil.Error, AttributeError, TypeError, ValueError, OverflowError):
        return None
    def optional_bytes(read):
        try:
            value = read()
            return value if type(value) is int and value >= 0 else None
        except (OSError, psutil.Error, AttributeError, TypeError, ValueError, OverflowError):
            return None
    total = optional_bytes(lambda: m.total)
    if total is not None and (total <= 0 or available > total):
        return None
    return {'available': available, 'total': total,
            'rss': optional_bytes(lambda: psutil.Process().memory_info().rss)}

def invalidate_failed_model_cache(name, release):
    """Do not hand out a suspect cached model to another acquisition.

    Existing references remain owned by their callers; only the cache lease
    is removed. Called under MODEL_LOCK before lookup or model loading.
    """
    failed = getattr(_local, 'failed_model_caches', None)
    if failed is not None and name in failed:
        release()
        failed.discard(name)


@contextmanager
def _local_model_scope(release_tts=False, *, cancel=None, task='AI', preflight=None, external=False, defer_handoff=False):
    """One process-local foreground lease; nested scopes do not evict live models."""
    global _active, _waiting
    started = time.monotonic()
    def check():
        if cancel is not None and cancel.is_set():
            raise InterruptedError('Đã hủy khi chờ tài nguyên AI')
    check()
    nested = bool(getattr(_local, 'depth', 0))
    acquired = False
    if not nested:
        with _state_lock: _waiting += 1
    try:
        while not MODEL_LOCK.acquire(timeout=.2): check()
        acquired = True
        try:
            check()
        except BaseException:
            MODEL_LOCK.release()
            raise
    finally:
        if not nested:
            with _state_lock: _waiting -= 1
    prior_ceiling = getattr(_local, 'cpu_ceiling', None)
    active_start = time.monotonic()
    if not nested:
        with _state_lock:
            _active += 1
            _metrics['admissions'] += 1
            _metrics['wait_seconds'] += active_start - started
    _local.depth = getattr(_local, 'depth', 0) + 1
    if not nested:
        _local.task = task
        _local.deferred_handoff = bool(defer_handoff)
    prior_tts_depth = getattr(_local, 'tts_depth', 0)
    _local.tts_depth = prior_tts_depth + int(task == 'TTS')
    # Track actual model acquisitions, not merely admission into a compatible task.
    lease_activity = {}
    admitted = False
    if not nested:
        _local.failed_model_caches = set()
    try:
        check()
        # Non-TTS preflight is validation, before an expensive model handoff.
        # TTS checks cold-load headroom after incompatible leases are evicted.
        if preflight is not None and task != 'TTS':
            preflight()
            check()
        if not nested:
            cache = sys.modules.get(__package__ + '.region_model_cache')
            if cache is not None: cache.reclaim(force=(not defer_handoff and task not in WHISPER_TASKS) or _profile == 'eco')
            ocr_cache = sys.modules.get(__package__ + '.rapid_model_cache')
            if ocr_cache is not None: ocr_cache.reclaim(force=(not defer_handoff and task not in OCR_TASKS) or _profile == 'eco')
            for name, module in (('region_model_cache', cache), ('rapid_model_cache', ocr_cache)):
                if module is not None:
                    stats = module.status()
                    lease_activity[name] = stats['hits'] + stats['loads']
        if nested:
            for name in ('region_model_cache', 'rapid_model_cache'):
                module = sys.modules.get(__package__ + '.' + name)
                if module is not None:
                    stats = module.status()
                    lease_activity[name] = stats['hits'] + stats['loads']
        if nested and getattr(_local, 'task', None) == 'TTS review':
            raise RuntimeError('Không thể nạp engine khác trong khi Whisper đang kiểm chứng TTS.')
        if (external or release_tts) and nested and prior_tts_depth:
            raise RuntimeError("Không thể chạy engine AI bên ngoài trong khi TTS đang sử dụng model.")
        if release_tts or (external and _has_loaded_tts()):
            from .production_runtime import release_tts as unload
            unload()
        check()
        if preflight is not None and task == 'TTS':
            preflight()
        check()
        if not nested:
            # A generic non-TTS job may otherwise reject admission while an
            # idle TTS lease still owns RAM. Never evict a live nested scope.
            if task != "TTS" and not (release_tts or external) and _has_loaded_tts():
                snapshot = memory_snapshot()
                if should_release_idle_tts(snapshot, _profile):
                    from .production_runtime import release_tts as unload
                    unload()
            admission_memory = protect_model_load(recover=True)
            _local.cpu_ceiling = _budget_from_snapshot(8, admission_memory)
        check()
        admitted = True
        yield
        if not nested:
            # Nested acquisitions belong to the outer lease too, even when
            # the outer task is a composite recovery or evidence operation.
            for name, compatible in (('region_model_cache', WHISPER_TASKS),
                                     ('rapid_model_cache', OCR_TASKS)):
                cache = sys.modules.get(__package__ + '.' + name)
                if cache is not None:
                    stats = cache.status()
                    used = stats['hits'] + stats['loads'] > lease_activity.get(name, 0)
                    if name in _local.failed_model_caches:
                        cache.release()
                        continue
                    if used:
                        cache.touch()
                    if used or task in compatible:
                        cache.reclaim()
    except BaseException:
        # A cancelled/cache-only task must not evict a healthy warm model.
        # If activity cannot be verified (e.g. preflight failed before the
        # baseline), leave the idle lease unchanged; no inference was admitted.
        if nested and admitted:
            # Defer eviction until the outer owner exits; it may hold a live
            # reference. A caught nested error must not renew a suspect cache.
            for name in ('region_model_cache', 'rapid_model_cache'):
                module = sys.modules.get(__package__ + '.' + name)
                if module is not None:
                    stats = module.status()
                    if stats['hits'] + stats['loads'] > lease_activity.get(name, 0):
                        _local.failed_model_caches.add(name)
        if not nested:
            for name in ('region_model_cache', 'rapid_model_cache'):
                cache = sys.modules.get(__package__ + '.' + name)
                if cache is None:
                    continue
                stats = cache.status()
                activity = stats['hits'] + stats['loads']
                baseline = lease_activity.get(name, 0)
                if name in _local.failed_model_caches:
                    cache.release()
                elif activity > baseline and name in lease_activity:
                    cache.release()
                elif name not in lease_activity and stats['cached'] and admitted:
                    # Cache imported during inference: no previous warm lease.
                    cache.release()
        raise
    finally:
        _local.depth -= 1
        _local.tts_depth = prior_tts_depth
        if not nested:
            del _local.task
            del _local.deferred_handoff
            del _local.failed_model_caches
            if prior_ceiling is not None:
                _local.cpu_ceiling = prior_ceiling
            elif hasattr(_local, 'cpu_ceiling'):
                del _local.cpu_ceiling
            with _state_lock:
                _active -= 1
                _metrics['active_seconds'] += time.monotonic() - active_start
        if acquired: MODEL_LOCK.release()



@contextmanager
def model_scope(release_tts=False, *, cancel=None, task='AI', preflight=None, external=False, defer_handoff=False):
    from .process_admission import model_admission
    with model_admission(cancel=cancel):
        with _local_model_scope(release_tts=release_tts, cancel=cancel, task=task, preflight=preflight, external=external, defer_handoff=defer_handoff):
            yield

def activate_speaker_handoff(cancel=None):
    """Evict idle engines immediately before a real isolated Sherpa worker.

    The caller holds model admission; nested live TTS/Whisper review remains
    protected. A normal cache hit never reaches this boundary.
    """
    if cancel is not None and cancel.is_set():
        raise InterruptedError('Đã hủy trước khi nạp Sherpa')
    if not getattr(_local, 'depth', 0):
        raise RuntimeError('Sherpa handoff requires model admission')
    if getattr(_local, 'tts_depth', 0) or current_model_task() == 'TTS review':
        raise RuntimeError('Không thể nạp Sherpa khi engine khác đang hoạt động.')
    if getattr(_local, 'deferred_handoff', False):
        for name in ('region_model_cache', 'rapid_model_cache'):
            cache = sys.modules.get(__package__ + '.' + name)
            if cache is not None:
                cache.reclaim(force=True)
        _local.deferred_handoff = False
    if _has_loaded_tts():
        from .production_runtime import release_tts
        release_tts()
    protect_model_load(recover=True)


def coordinated_speaker(fn):
    signature = inspect.signature(fn)
    @wraps(fn)
    def run(*args, **kwargs):
        with model_scope(cancel=signature.bind_partial(*args, **kwargs).arguments.get('cancel'),
                         task=fn.__name__, defer_handoff=True):
            if getattr(_local, 'tts_depth', 0) or current_model_task() == 'TTS review':
                raise RuntimeError('Không thể phân vai khi engine khác đang hoạt động.')
            return fn(*args, **kwargs)
    return run


def _cancel_arg(fn, args, kwargs):
    return inspect.signature(fn).bind_partial(*args, **kwargs).arguments.get('cancel')


def coordinated_model(fn):
    signature = inspect.signature(fn)
    @wraps(fn)
    def run(*args, **kwargs):
        with model_scope(release_tts=True, cancel=signature.bind_partial(*args, **kwargs).arguments.get('cancel'), task=fn.__name__):
            return fn(*args, **kwargs)
    return run


def resource_plan():
    """One fresh memory sample for admission and reporting; no background polling."""
    memory = memory_snapshot()
    return {'cpu_threads': cpu_budget(snapshot=memory),
            'memory_at_start': memory, 'memory_tier': hardware_memory_tier(memory), 'profile': _profile, 'director': resource_status()}


def disk_snapshot(path):
    """Free and total bytes for the filesystem that will receive temporary data."""
    from pathlib import Path
    try:
        import shutil
        target = Path(path).expanduser()
        while not target.exists() and target != target.parent:
            target = target.parent
        usage = shutil.disk_usage(target if target.exists() else Path.cwd())
        return {'free': usage.free, 'total': usage.total, 'path': str(target.resolve())}
    except (OSError, RuntimeError):
        return None


def resource_warnings(memory, disk):
    """Advisory thresholds, not predictions of model or encode requirements."""
    warnings = []
    if memory and memory['available'] < 2 * 2**30:
        warnings.append('RAM rất thấp; nên dừng ứng dụng khác')
    elif memory and memory['available'] < 4 * 2**30:
        warnings.append('RAM thấp; giảm luồng CPU')
    if disk and disk['free'] < 2 * 2**30:
        warnings.append('Đĩa xuất dưới 2 GiB; kiểm tra trước khi render')
    return warnings


def hardware_memory_tier(snapshot):
    """Advisory tier based on usable physical RAM, not model capacity."""
    total = snapshot.get("total") if snapshot else None
    if not isinstance(total, (int, float)) or total <= 0:
        return "unknown"
    return "8GB" if total <= 9*2**30 else "16GB" if total <= 18*2**30 else "higher"


def should_release_idle_tts(snapshot, profile):
    """At task boundaries only; never infer pressure from missing telemetry."""
    return profile == 'eco' or hardware_memory_tier(snapshot) == '8GB' or (snapshot is not None and snapshot['available'] < 4 * 2**30)


def reclaim_idle_tts():
    """Best effort, nonblocking: do not interrupt another model operation."""
    if getattr(_local, 'depth', 0):
        return False  # RLock is reentrant; an active scope is not idle.
    if not MODEL_LOCK.acquire(blocking=False):
        return False
    try:
        cache = sys.modules.get(__package__ + ".region_model_cache")
        if cache is not None: cache.reclaim(force=_profile == "eco")
        ocr_cache = sys.modules.get(__package__ + '.rapid_model_cache')
        if ocr_cache is not None: ocr_cache.reclaim(force=_profile == 'eco')
        if not should_release_idle_tts(memory_snapshot(), _profile):
            return False
        if not _has_loaded_tts():
            return False
        from .production_runtime import release_tts
        release_tts()
        return True
    finally:
        MODEL_LOCK.release()



def reclaim_for_forecast():
    """Release idle native leases in this process before a predicted tight job."""
    if getattr(_local, 'depth', 0) or not MODEL_LOCK.acquire(blocking=False):
        return False
    try:
        reclaimed = False
        for module in ('region_model_cache', 'rapid_model_cache'):
            cache = sys.modules.get(__package__ + '.' + module)
            if cache is not None and cache.status()['cached']:
                cache.release()
                reclaimed = True
        if _has_loaded_tts():
            from .production_runtime import release_tts
            release_tts()
            reclaimed = True
        return reclaimed
    finally:
        MODEL_LOCK.release()

def coordinated_external_model(fn):
    """Hold the model lock during external inference; reclaim only an already loaded TTS."""
    signature = inspect.signature(fn)
    @wraps(fn)
    def run(*args, **kwargs):
        with model_scope(cancel=signature.bind_partial(*args, **kwargs).arguments.get('cancel'), task=fn.__name__, external=True):
            return fn(*args, **kwargs)
    return run
