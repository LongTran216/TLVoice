"""Task-local verification ledger. Budgets limit optional work, never primary ASR.
Exact CTC reuse is scoped to one model session; no approximate audio matching.
"""
from collections import OrderedDict
import hashlib
import math
from time import perf_counter


class VerificationDirector:
    def __init__(self, duration, selective, cancel=None, inference=None):
        self.cancel = cancel
        self.inference = inference
        self.selective = selective
        self.limit = max(1, math.ceil(duration / 60)) * 12 if selective else None
        self.seconds_limit = max(1, math.ceil(duration / 60)) * 60 if selective else None
        self.report = dict(schema=1, selective=selective, region_limit=self.limit,
                           audio_seconds_limit=self.seconds_limit, reserved_regions=0,
                           reserved_seconds=0.0, stages={}, ctc_calls=0,
                           ctc_cache_hits=0, ctc_seconds=0.0)
        self.cache = OrderedDict()
        self._engine = None

    def check(self):
        if self.cancel is not None and self.cancel.is_set():
            raise InterruptedError('Đã hủy điều phối kiểm chứng')

    def select(self, stage, items, window, priority=lambda x: 0, *, unlimited=False):
        self.check()
        items = list(items)
        chosen = set()
        # Reserve capacity for downstream acoustic confirmation; otherwise
        # independent candidates could consume the entire shared budget.
        stage_limit = self.limit // 4 if self.limit is not None and stage == "whisper_context" else self.limit // 2 if self.limit is not None and stage == "independent" else self.limit
        stage_seconds = self.seconds_limit / 4 if self.seconds_limit is not None and stage == "whisper_context" else self.seconds_limit / 2 if self.seconds_limit is not None and stage == "independent" else self.seconds_limit
        used_seconds = 0.0
        stats = self.report['stages'].setdefault(stage, dict(candidates=0, selected=0, deferred=0, selected_seconds=0.0))
        stats['candidates'] += len(items)
        for i in sorted(range(len(items)), key=lambda i: (-priority(items[i]), i)):
            self.check()
            a,b = window(items[i]); seconds = b-a
            if not math.isfinite(seconds) or seconds <= 0: continue
            if self.limit is not None and not unlimited and (self.report['reserved_regions'] >= self.limit or self.report['reserved_seconds']+seconds > self.seconds_limit or stats['selected']+len(chosen)>=stage_limit or stats['selected_seconds']+used_seconds+seconds>stage_seconds):
                continue
            chosen.add(i)
            used_seconds += seconds
            if math.isfinite(seconds):
                self.report['reserved_regions'] += 1
                self.report['reserved_seconds'] += seconds
        stats['selected'] += len(chosen); stats['deferred'] += len(items)-len(chosen)
        stats['selected_seconds'] += used_seconds
        return [x for i,x in enumerate(items) if i in chosen], [x for i,x in enumerate(items) if i not in chosen]

    def release_independent(self, a, b):
        """Refund one unused independent reservation; called only by its owner."""
        self.check()
        stats = self.report['stages']['independent']
        seconds = b-a
        stats['selected'] -= 1
        stats['selected_seconds'] = max(0., stats['selected_seconds']-seconds)
        self.report['reserved_regions'] -= 1
        self.report['reserved_seconds'] = max(0., self.report['reserved_seconds']-seconds)
        stats['released'] = stats.get('released',0)+1

    def reserve_independent_replacement(self, a, b):
        self.check()
        stats = self.report['stages']['independent']
        seconds = b-a
        r = self.report
        if (not math.isfinite(seconds) or seconds <= 0 or
                r['reserved_regions'] >= self.limit or r['reserved_seconds']+seconds > self.seconds_limit or
                stats['selected'] >= self.limit//2 or stats['selected_seconds']+seconds > self.seconds_limit/2):
            return False
        stats['selected'] += 1
        stats['selected_seconds'] += seconds
        stats['deferred'] -= 1
        stats['replacements'] = stats.get('replacements',0)+1
        r['reserved_regions'] += 1
        r['reserved_seconds'] += seconds
        return True

    def align(self, engine, pcm, text, *, explicit=False):
        self.check()
        import numpy as np
        # Never share evidence between different model sessions. Keep a strong
        # reference to avoid identity reuse after garbage collection.
        if engine is not self._engine:
            self.cache.clear()
            self._engine = engine
        audio = np.ascontiguousarray(pcm, dtype=np.float32)
        key = (audio.shape, hashlib.sha256(memoryview(audio).cast("B")).digest(), text)
        if key in self.cache:
            self.report['ctc_cache_hits'] += 1
            self.cache.move_to_end(key)
            return self.cache[key]
        from contextlib import nullcontext
        with self.inference.attempt('ctc', audio.size/16000, explicit=explicit) if self.inference is not None else nullcontext():
            start = perf_counter(); self.report['ctc_calls'] += 1
            try:
                value = engine(pcm, text)
            finally:
                self.report['ctc_seconds'] += perf_counter()-start
        self.check()
        if value is None or (len(value)==2 and all(math.isfinite(x) for x in value) and 0<=value[0]<value[1]):
            self.cache[key] = None if value is None else tuple(value)
            if len(self.cache)>128: self.cache.popitem(last=False)
        return value
