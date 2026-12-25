"""Small export-local LRU of exact visual evidence; no approximate reuse.

The byte limit covers retained pixel arrays, including repaired results.  A
small entry limit bounds comparison work and Python metadata. Never return
mutable internal arrays to callers without an explicit copy at the boundary.
"""
from collections import deque


class ExactVisualCache:
    def __init__(self, max_bytes=8*1024*1024, max_entries=4):
        self.max_bytes = max(0, int(max_bytes))
        self.max_entries = max(1, int(max_entries))
        self._entries = deque()  # oldest first
        self.bytes_used = 0

    @property
    def latest(self):
        return self._entries[-1] if self._entries else None

    def clear(self):
        self._entries.clear()
        self.bytes_used = 0

    def get(self, key, crop):
        import numpy as np
        if not crop.nbytes or crop.nbytes > self.max_bytes:
            return None
        for i in range(len(self._entries)-1, -1, -1):
            old_key, original, value, cost = self._entries[i]
            if (key == old_key and crop.dtype == original.dtype
                    and crop.shape == original.shape and np.array_equal(crop, original)):
                del self._entries[i]
                self._entries.append((old_key, original, value, cost))
                return value
        return None

    def put(self, key, crop, value, *, extra_bytes=0):
        cost = crop.nbytes + max(0, int(extra_bytes))
        if not crop.nbytes or cost > self.max_bytes:
            return
        while self._entries and (len(self._entries) >= self.max_entries
                                 or self.bytes_used + cost > self.max_bytes):
            self.bytes_used -= self._entries.popleft()[3]
        self._entries.append((key, crop.copy(), value, cost))
        self.bytes_used += cost
