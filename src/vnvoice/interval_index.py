"""Exact half-open interval lookup for recognition planning, no timing changes."""
from bisect import bisect_left, bisect_right


class IntervalIndex:
    def __init__(self, rows, bounds):
        entries = sorted((a, b, i) for i, row in enumerate(rows)
                         for a, b in [bounds(row)] if a < b)
        self.entries = entries
        self.starts = [a for a, _, _ in entries]
        self.max_ends = []
        for _, b, _ in entries:
            self.max_ends.append(max(b, self.max_ends[-1]) if self.max_ends else b)
        self._block = 64
        blocks = (len(entries) + self._block - 1) // self._block
        self._leaf = 1 << max(0, (blocks - 1).bit_length())
        self._tree = [float('-inf')] * (2 * self._leaf)
        for j, (_, b, _) in enumerate(entries):
            k = self._leaf + j // self._block
            self._tree[k] = max(self._tree[k], b)
        for k in range(self._leaf - 1, 0, -1):
            self._tree[k] = max(self._tree[2*k], self._tree[2*k+1])

    def hits(self, start, end, *, touching=False):
        """Return original row indices; optionally include both query boundaries."""
        if start > end or (start == end and not touching):
            return []
        lo = (bisect_left if touching else bisect_right)(self.max_ends, start)
        hi = (bisect_right if touching else bisect_left)(self.starts, end)
        if hi - lo <= 128:
            return sorted(i for _, b, i in self.entries[lo:hi] if (b >= start if touching else b > start))
        result = []
        block = self._block
        stack = [(1, 0, self._leaf)]
        while stack:
            node, a, b = stack.pop()
            if a*block >= hi or b*block <= lo or (self._tree[node] < start if touching else self._tree[node] <= start):
                continue
            if b-a == 1:
                result.extend(i for _, finish, i in self.entries[max(lo,a*block):min(hi,b*block)] if (finish >= start if touching else finish > start))
            else:
                mid = (a+b)//2
                stack.extend(((2*node,a,mid),(2*node+1,mid,b)))
        return sorted(result)
