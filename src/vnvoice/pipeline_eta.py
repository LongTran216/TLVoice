"""Conditional pipeline forecast from comparable prior executed stages."""
import math
from .progress_events import PhaseRateEstimator


def valid_seconds(v):
    return type(v) in (int, float) and math.isfinite(v) and v > 0


class PipelineETA:
    def __init__(self, stages, clock=None):
        self.stages = tuple(stages)
        self.history = {}
        self.stage = None
        self.rate = PhaseRateEstimator() if clock is None else PhaseRateEstimator(clock)

    def restore(self, previous, profile):
        self.history = {}
        if not isinstance(previous, dict) or previous.get('eta_profile') != profile:
            return
        raw = previous.get('eta_history', {})
        if isinstance(raw, dict):
            self.history = {k: v for k,v in raw.items() if k in self.stages and valid_seconds(v)}

    def completed(self, name, record):
        if record.get('status') == 'executed' and valid_seconds(record.get('elapsed_seconds')):
            self.history[name] = record['elapsed_seconds']

    def observe(self, name, done, total, *, running=False):
        if name not in self.stages or not running:
            return None
        if name != self.stage:
            self.stage = name
            self.rate.samples.clear(); self.rate.previous = None
        current = self.rate.observe(done, total)
        future = self.stages[self.stages.index(name)+1:]
        if current is None or any(n not in self.history for n in future):
            return None
        return current + sum(self.history[n] for n in future)
