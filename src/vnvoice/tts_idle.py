"""Bounded idle lifetime for VieNeu; one timer, weak references, shared policy."""
import logging
from weakref import WeakKeyDictionary
from threading import Timer
from time import monotonic
from .model_lease_policy import idle_seconds

TTL = 90
INTERVAL = 15
_engines = WeakKeyDictionary()
_timer = None
_generation = 0


def _dispose(engine):
    """Detach first; explicitly close native SDK once, even on cleanup failure."""
    sdk = getattr(engine, '_tts', None)
    if sdk is None:
        return False
    engine._tts = None
    if hasattr(engine, "_reference_cache"):
        engine._reference_cache.clear()
        engine._reference_capable = False
    for attr in ('_threads', '_loaded_inventory'):
        if hasattr(engine, attr):
            setattr(engine, attr, None)
    try:
        close = getattr(sdk, 'close', None)
        if callable(close):
            close()
    except Exception:
        logging.getLogger(__name__).warning('VieNeu SDK cleanup failed', exc_info=True)
    return True


def _schedule():
    global _timer, _generation
    if not _engines:
        _generation += 1
        if _timer is not None: _timer.cancel()
        _timer = None
        return
    if _timer is not None:
        return
    _generation += 1
    generation = _generation
    def expire():
        global _timer
        from .resource_runtime import MODEL_LOCK, memory_snapshot, _profile
        with MODEL_LOCK:
            if generation != _generation: return
            _timer = None
            memory = memory_snapshot()
            now = monotonic()
            for engine, (used, reused) in list(_engines.items()):
                ttl = idle_seconds(memory, _profile, reused=reused, tts=True)
                if not engine.ready or not ttl or now-used >= ttl:
                    _dispose(engine)
                    _engines.pop(engine, None)
            _schedule()
    _timer = Timer(INTERVAL, expire); _timer.daemon = True; _timer.start()


def touch(engine):
    if engine.ready:
        _engines[engine] = (monotonic(), engine in _engines)
        _schedule()


def has_ready():
    """Inspect all tracked engines under MODEL_LOCK, not only service.engine."""
    return any(engine.ready for engine in list(_engines))


def release(engine=None):
    """Caller holds MODEL_LOCK; no release while native inference is running."""
    targets = list(_engines) if engine is None else [engine]
    released = False
    for target in targets:
        # Dispose by actual SDK ownership, even for untracked legacy engines.
        released = _dispose(target) or released
        try:
            _engines.pop(target, None)
        except TypeError:
            # Non-weakrefable legacy engine cannot be registered.
            pass
    _schedule()
    return released


def release_other_idle(engine):
    """At outer TTS admission only: keep the requested SDK, release other idle SDKs.

    Never call from a nested model scope where another engine may be in use.
    The model lock is held by the caller.
    """
    released = 0
    for target in list(_engines):
        if target is not engine:
            released += int(release(target))
    return released
