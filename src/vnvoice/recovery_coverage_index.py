"""Exact task-local coverage index; no inference or speech validity decisions."""
from collections import OrderedDict
from .speech_first import union
from .speech_workspace import SpeechIntervalIndex
from .dialogue_recovery import cue_coverage
from .interval_geometry import residual_groups


class RecoveryCoverageIndex:
    def __init__(self, cues):
        self.index = SpeechIntervalIndex(self._spans(cues))
        self.delta = []
        self.queries = 0
        self.rebuilds = 0
        self.cache_hits = 0
        self._residual_cache = OrderedDict()

    @staticmethod
    def _spans(cues):
        return [(a,b) for a,b in cue_coverage(cues) if b>a]

    def add(self, cues):
        spans = self._spans(cues)
        if not spans:
            return
        self._residual_cache.clear()
        self.delta.extend(spans)
        if len(self.delta) >= 64:
            self.index = SpeechIntervalIndex([*self.index.spans, *self.delta])
            self.delta.clear()
            self.rebuilds += 1

    def residual(self, regions, minimum=100):
        self.queries += 1
        # A planning snapshot is queried repeatedly by cache replay, cost
        # estimation and dispatch. Cache exact answers only until coverage grows.
        # Keep both the key and result bounded; never retain a large transcript.
        regions = tuple((a, b) for a, b in regions)
        key = (minimum, regions) if len(regions) <= 128 else None
        if key is not None and key in self._residual_cache:
            self.cache_hits += 1
            self._residual_cache.move_to_end(key)
            return list(self._residual_cache[key])
        out = []
        for a, b in union(regions):
            a = max(0,a)
            if b <= a:
                continue
            spans = union([*self.index.visible(a, b),
                           *((x, y) for x, y in self.delta if x < b and y > a)])
            for _, gaps in residual_groups([(a,b)], spans, minimum):
                out.extend(gaps)
        if key is not None and len(out) <= 128:
            self._residual_cache[key] = tuple(out)
            if len(self._residual_cache) > 256:
                self._residual_cache.popitem(last=False)
        return out
