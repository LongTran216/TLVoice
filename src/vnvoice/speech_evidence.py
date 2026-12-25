"""Bounded process-local memoization of exact built-in VAD inputs.

No cross-process persistence, no reuse across different window boundaries,
options, or detector implementations. Coordinates are relative samples.
"""
from collections import OrderedDict
from dataclasses import asdict, is_dataclass
from hashlib import sha256
from threading import Lock, RLock
from numbers import Integral
from time import perf_counter
import os
import numpy as np
from .cache_telemetry import record

_MAX_ENTRIES = 256
_MAX_BYTES = 1024 * 1024
_cache = OrderedDict()
_bytes = 0
_lock = Lock()
# Bounded striped locks: identical keys serialize, unrelated keys usually do not.
_flights = tuple(RLock() for _ in range(64))
_epoch = 0


def clear():
    global _bytes, _epoch
    with _lock:
        _epoch += 1
        _cache.clear()
        _bytes = 0


def detect_spans(detector, x, options, rate=16000, *, cancel=None):
    global _bytes
    started = perf_counter()
    def check():
        if cancel is not None and cancel.is_set():
            raise InterruptedError("Đã hủy khi phân tích VAD")
    check()
    def infer():
        check()
        spans = []
        for t in detector(x, options, sampling_rate=rate):
            a, b = t['start'], t['end']
            if not isinstance(a, Integral) or not isinstance(b, Integral) or isinstance(a, (bool, np.bool_)) or isinstance(b, (bool, np.bool_)):
                raise ValueError('VAD sample coordinates must be integers')
            spans.append((int(a), int(b)))
        check()
        return spans
    # Only immutable, canonical option values and exact float32 PCM qualify.
    if os.environ.get('VNVOICE_DISABLE_VAD_CACHE') == '1' or not is_dataclass(options) or not isinstance(x, np.ndarray) or x.ndim != 1 or x.dtype != np.float32 or not x.flags.c_contiguous:
        record('vad_evidence', 'bypass', perf_counter()-started)
        return infer()
    try:
        values = tuple(sorted(asdict(options).items()))
        key = (detector, type(options), values, rate, len(x), sha256(memoryview(x).cast('B')).digest())
        hash(key)
    except (TypeError, ValueError):
        record('vad_evidence', 'bypass', perf_counter()-started)
        return infer()
    flight = _flights[hash(key) % len(_flights)]
    waited = not flight.acquire(blocking=False)
    if waited:
        while not flight.acquire(timeout=.1):
            check()
    try:
        check()
        # Recheck after waiting: another caller may have published the evidence.
        # Do not reuse under the original key if the input changed while waiting.
        if waited and sha256(memoryview(x).cast('B')).digest() != key[-1]:
            record('vad_evidence', 'bypass', perf_counter()-started)
            return infer()
        with _lock:
            epoch = _epoch
            if key in _cache:
                spans, size = _cache[key]
                _cache.move_to_end(key)
                record('vad_evidence', 'hit', perf_counter()-started)
                return list(spans)
        record('vad_evidence', 'miss')
        try:
            spans = infer()
        except Exception:
            record('vad_evidence', 'error', perf_counter()-started)
            raise
        if not all(0 <= a < b <= len(x) for a,b in spans):
            return spans
        size = 1024 + 128 * len(spans)
        if size > _MAX_BYTES:
            return spans
        if sha256(memoryview(x).cast('B')).digest() != key[-1]:
            return spans
        with _lock:
            if epoch != _epoch:
                return spans
            old = _cache.pop(key, None)
            if old is not None:
                _bytes -= old[1]
            _cache[key] = (tuple(spans), size)
            _bytes += size
            while len(_cache) > _MAX_ENTRIES or _bytes > _MAX_BYTES:
                _, (_, removed) = _cache.popitem(last=False)
                _bytes -= removed
        record('vad_evidence', 'store', perf_counter()-started)
        return spans
    finally:
        flight.release()
