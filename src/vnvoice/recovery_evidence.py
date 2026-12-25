"""Task-local exact PCM evidence shared by recovery engines.
No ASR confidence inference: a nonzero sample is not proof of speech.
Never reuse evidence across audio streams or tasks.
"""
from collections import OrderedDict
from bisect import bisect_left, bisect_right, insort


class PCMRecoveryEvidence:
    def __init__(self, limit=4096):
        self.limit = max(1, limit)
        self.ranges = OrderedDict()
        self.hits = self.scans = self.bytes_read = 0
        self._starts = {False: [], True: []}
        self._ends = {False: [], True: []}

    def lookup(self, a, b):
        key = (a, b)
        if key in self.ranges:
            self.hits += 1
            self.ranges.move_to_end(key)
            return self.ranges[key]
        # A containing silent range proves silence in a subset; a contained
        # nonzero range proves a signal in a superset. Never reverse these.
        if a >= b:
            return None
        silent = self._contains(a, b, False)
        signal = self._contains(a, b, True)
        if silent or signal:
            self.hits += 1
            if silent and signal:
                # Preserve legacy precedence even for contradictory input.
                for (lo, hi), value in self.ranges.items():
                    if (not value and lo <= a < b <= hi) or (value and a <= lo < hi <= b):
                        return value
            return bool(signal)
        return None

    def _contains(self, a, b, signal):
        starts, ends = self._starts[signal], self._ends[signal]
        # Select the smaller endpoint candidate set without copying a slice.
        if signal:
            i = bisect_left(starts, (a,))
            j = bisect_right(ends, (b, float('inf')))
            if len(starts) - i <= j:
                return any(starts[k][1] <= b for k in range(i, len(starts)))
            return any(ends[k][1] >= a for k in range(j))
        i = bisect_right(starts, (a, float('inf')))
        j = bisect_left(ends, (b,))
        if i <= len(ends) - j:
            return any(starts[k][1] >= b for k in range(i))
        return any(ends[k][1] <= a for k in range(j, len(ends)))

    def _remove(self, key, signal):
        a, b = key
        if a < b:
            self._starts[signal].pop(bisect_left(self._starts[signal], (a,b)))
            self._ends[signal].pop(bisect_left(self._ends[signal], (b,a)))

    def remember(self, a, b, signal, byte_count):
        self.scans += 1
        self.bytes_read += byte_count
        key = (a, b)
        signal = bool(signal)
        if key in self.ranges:
            self._remove(key, self.ranges[key])
        self.ranges[key] = signal
        self.ranges.move_to_end(key)
        if a < b:
            insort(self._starts[signal], (a,b))
            insort(self._ends[signal], (b,a))
        while len(self.ranges) > self.limit:
            old, value = self.ranges.popitem(last=False)
            self._remove(old, value)

    def report(self):
        return dict(hits=self.hits, scans=self.scans, bytes_read=self.bytes_read,
                    entries=len(self.ranges))


def evidence_for(stream):
    return getattr(stream, '_vnvoice_recovery_evidence', None)


class SpectralRecoveryEvidence:
    """Exact interval profiles for one immutable, open PCM stream. No PCM retained."""
    def __init__(self, limit=512):
        self.limit=max(1,min(4096,int(limit)))
        self.entries=OrderedDict()
        self.hits=self.scans=self.bytes_avoided=0

    def profile(self, stream, a, b, reader, profiler):
        key=(a,b)
        if key in self.entries:
            self.hits+=1
            self.bytes_avoided+=2*(b-a)
            self.entries.move_to_end(key)
            return dict(self.entries[key])
        value=profiler(reader(stream,a,b))
        self.scans+=1
        self.entries[key]=tuple(value.items())
        while len(self.entries)>self.limit:
            self.entries.popitem(last=False)
        return dict(value)

    def report(self):
        return dict(hits=self.hits,scans=self.scans,bytes_avoided=self.bytes_avoided,entries=len(self.entries))
