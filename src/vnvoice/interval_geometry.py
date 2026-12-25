"""Shared half-open interval geometry, independent of time units and ASR engines.

Callers own rounding, validity, placeholders, minimum duration and evidence policy.
"""
from bisect import bisect_left, bisect_right


def union(spans):
    out = []
    for a, b in sorted(spans):
        if b <= a:
            continue
        if out and a <= out[-1][1]:
            out[-1] = (out[-1][0], max(b, out[-1][1]))
        else:
            out.append((a, b))
    return out


def residual_groups(spans, covered, minimum):
    """Sweep normalized disjoint ranges; retain each target's original context."""
    i = 0
    for a, b in spans:
        while i < len(covered) and covered[i][1] <= a:
            i += 1
        pos = a
        j = i
        fragments = []
        while j < len(covered) and covered[j][0] < b:
            x, y = covered[j]
            if x > pos and x - pos >= minimum:
                fragments.append((pos, x))
            pos = max(pos, y)
            j += 1
        if b > pos and b - pos >= minimum:
            fragments.append((pos, b))
        yield (a, b), fragments


def subtract(spans, covered, minimum):
    """Normalize both operands; never produce duplicate or zero-length gaps."""
    return [gap for _, gaps in residual_groups(union(spans), union(covered), minimum)
            for gap in gaps]


class OccupiedIndex:
    """Task-local mutable union, with O(log n + k) visible-range queries.

    Additions update only the affected slice. No per-query full transcript scan.
    """
    def __init__(self, spans=()):
        self.spans = union(spans)
        self.starts = [a for a, _ in self.spans]
        self.ends = [b for _, b in self.spans]

    def visible(self, a, b):
        if b <= a:
            return []
        return self.spans[bisect_right(self.ends, a):bisect_left(self.starts, b)]

    def overlaps(self, a, b):
        if b <= a:
            return False
        i = bisect_right(self.ends, a)
        return i < len(self.spans) and self.starts[i] < b

    def add(self, a, b):
        if b <= a:
            return
        i = bisect_left(self.ends, a)
        j = bisect_right(self.starts, b)
        if i < j:
            a, b = min(a, self.starts[i]), max(b, self.ends[j-1])
        self.spans[i:j] = [(a,b)]
        self.starts[i:j] = [a]
        self.ends[i:j] = [b]
