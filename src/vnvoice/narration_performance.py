"""Short rolling estimate for chunk production, not a deadline or benchmark."""
from collections import deque
from statistics import median
import time
import math

class ProgressEstimate:
    def __init__(self, total, clock=time.monotonic):
        self.total, self.clock = total, clock
        self.samples = deque(maxlen=7)
        self.reset(0)

    def reset(self, done):
        self.done, self.last = done, self.clock()
        self.samples.clear()

    def observe(self, done):
        if done == self.done: return None
        if done != self.done + 1 or done >= self.total:
            self.reset(done)
            return None
        now = self.clock()
        elapsed = now - self.last
        self.done, self.last = done, now
        if not math.isfinite(elapsed) or elapsed < 0:
            self.samples.clear(); return None
        self.samples.append(elapsed)
        if len(self.samples) < 3: return None
        # Very fast cached chunks make a new-synthesis forecast misleading.
        if min(self.samples) < .1 or max(self.samples) > 5 * max(.1, min(self.samples)):
            return None
        seconds = median(self.samples) * (self.total - done)
        if seconds < 60: return '< 1 phút (chưa gồm ghép/kiểm chứng)'
        return f'~{math.ceil(seconds/60)} phút (chưa gồm ghép/kiểm chứng)'
