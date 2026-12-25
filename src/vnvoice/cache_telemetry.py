"""Small process-local counters for existing independent, validated caches.

No extra reads, source paths, text, global cache keys or persistent metadata.
Worker processes keep their existing task-specific reports; do not sum these
counters across processes as if they were a single global measurement.
"""
from threading import Lock
from functools import wraps
from time import perf_counter

_NAMES = frozenset(('pcm', 'regional_evidence', 'asr_evidence', 'speaker_result',
                    'speaker_embedding', 'narration_audio', 'vad_evidence', 'speech_chunks'))
_lock = Lock()
_stats = {}


def record(name, outcome, elapsed=0.):
    if name not in _NAMES or outcome not in ('hit', 'miss', 'store', 'error', 'bypass'):
        raise ValueError('Unknown cache event')
    with _lock:
        row = _stats.setdefault(name, dict(hit=0, miss=0, store=0, error=0, bypass=0, seconds=0.))
        row[outcome] += 1
        row['seconds'] += elapsed


def snapshot():
    with _lock:
        return {name: dict(row) for name, row in _stats.items()}


def delta(before, after):
    return {name: {k: round(v-before.get(name, {}).get(k, 0), 6) for k, v in row.items()}
            for name, row in after.items()}


def observe(name, classify):
    """Observe existing return values, never change validation or retry logic."""
    def decorate(fn):
        @wraps(fn)
        def run(*args, **kwargs):
            started = perf_counter()
            try:
                result = fn(*args, **kwargs)
            except Exception:
                record(name, 'error', perf_counter()-started)
                raise
            record(name, classify(result, args, kwargs), perf_counter()-started)
            return result
        return run
    return decorate
