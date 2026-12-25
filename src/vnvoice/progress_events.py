"""Thread-safe, stage-aware measured progress. Unknown work never gets fake percent."""
from __future__ import annotations
from dataclasses import dataclass
from threading import RLock
import math
import time

@dataclass(frozen=True)
class ProgressEvent:
    stage: str
    done: float | None
    total: float | None
    percent: float | None
    elapsed_seconds: float
    eta_seconds: float | None

class ProgressTracker:
    def __init__(self, callback=None):
        self.callback = callback
        self.lock = RLock()
        self.started = time.monotonic()
        self.stage_started = self.started
        self.stage = ''
        self.last_fraction = 0.0
        self.last_event = None

    def report(self, stage, done=None, total=None):
        if (done is None) != (total is None):
            raise ValueError('done and total must both be supplied or omitted')
        stage = str(stage)
        with self.lock:
            now = time.monotonic()
            if stage != self.stage:
                self.stage_started = now
                self.last_fraction = 0.0
            elapsed = max(0.0, now - self.started)
            if done is None:
                event = ProgressEvent(stage, None, None, None, elapsed, None)
            else:
                done, total = float(done), float(total)
                if not (math.isfinite(done) and math.isfinite(total) and 0 <= done <= total and total > 0):
                    raise ValueError('invalid progress units')
                fraction = max(self.last_fraction, done / total)
                self.last_fraction = fraction
                percent = min(99.0, round(fraction * 100, 2))
                stage_elapsed = max(0.0, now - self.stage_started)
                eta = stage_elapsed * (1 / fraction - 1) if 0 < fraction < 1 else None
                event = ProgressEvent(stage, done, total, percent, elapsed, eta)
            self.stage = stage
            self.last_event = event
        if self.callback:
            self.callback(event)
        return event


class PhaseRateEstimator:
    """Bounded measured-unit estimate for one phase, never a whole-task ETA.

    Start from an observed baseline (including checkpoint resumes), suppress
    estimates on jumps backwards/changed work totals and unstable throughput.
    """
    def __init__(self, clock=time.monotonic):
        from collections import deque
        self.clock = clock
        self.samples = deque(maxlen=5)
        self.previous = None

    def observe(self, done, total):
        from statistics import median
        if (type(done) not in (int, float) or type(total) not in (int, float)
                or not math.isfinite(done) or not math.isfinite(total)
                or not 0 <= done <= total or total <= 0):
            self.samples.clear(); self.previous = None
            return None
        now = self.clock()
        last = self.previous
        if last is None or last[1] != total or done < last[0] or now < last[2]:
            self.samples.clear(); self.previous = (done, total, now)
            return None
        if done == last[0]:
            return None
        self.previous = (done, total, now)
        if done >= total:
            self.samples.clear()
            return None
        dt, units = now-last[2], done-last[0]
        # Near-instant checkpoint/cached work is not representative of inference.
        if dt < .1 or units <= 0:
            self.samples.clear()
            return None
        self.samples.append((dt/units, dt))
        if len(self.samples) < 3 or sum(t for _, t in self.samples) < 2:
            return None
        rates = [r for r, _ in self.samples]
        if max(rates) > 4*min(rates):
            return None
        seconds = median(rates)*(total-done)
        return seconds if math.isfinite(seconds) and seconds >= 1 else None

    def label(self, done, total, stage):
        eta = self.observe(done, total)
        if eta is None:
            return stage
        seconds = max(1, math.ceil(eta))
        time_label = f'{seconds}s' if seconds < 60 else f'{math.ceil(seconds/60)} phút'
        return f'{stage} · Còn ~{time_label} cho giai đoạn này'
