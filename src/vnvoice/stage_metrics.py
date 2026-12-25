"""Task-local wall-clock measurements, with nested stages explicitly inclusive."""
from contextlib import contextmanager
from time import perf_counter


class StageMetrics:
    def __init__(self):
        self.started = perf_counter()
        self.stages = {}
        self.counters = {}

    @contextmanager
    def stage(self, name):
        start = perf_counter()
        try:
            yield
        finally:
            row = self.stages.setdefault(name, {'calls': 0, 'seconds': 0.0})
            row['calls'] += 1
            row['seconds'] += max(0., perf_counter() - start)

    def call(self, name, func, *args, **kwargs):
        with self.stage(name):
            return func(*args, **kwargs)

    def count(self, name):
        self.counters[name] = self.counters.get(name, 0) + 1

    def snapshot(self):
        return {'elapsed_seconds': max(0., perf_counter()-self.started),
                'stages': {k: dict(v) for k, v in self.stages.items()},
                'counters': dict(self.counters), 'timing': 'inclusive_wall_clock; nested stages must not be summed'}
