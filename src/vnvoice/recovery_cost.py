"""Task-local conservative admission estimate for optional ASR work."""
from collections import deque
import math


class RecoveryCost:
    def __init__(self):
        self.samples = deque(maxlen=32)
        self.warmed = False

    def observe(self, seconds, beam, elapsed):
        # First invocation may include lazy model initialization.
        if not self.warmed:
            self.warmed = True
            return
        if seconds > 0 and elapsed > 0 and math.isfinite(elapsed):
            self.samples.append((seconds, beam, elapsed))

    def lower_estimate(self, seconds, beam):
        comparable = [elapsed * min(1., seconds / length)
                      for length, b, elapsed in self.samples
                      if b == beam and .5 <= seconds / length <= 2.]
        # Do not extrapolate from one slow call, a different beam or a much
        # longer clip. Discount even the fastest comparable observation.
        return .75 * min(comparable) if len(comparable) >= 3 else None
