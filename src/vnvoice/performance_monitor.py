"""Best-effort sampled telemetry; incomplete RSS samples are reported separately."""
from threading import Event, Thread
from time import monotonic

class PerformanceMonitor:
    def __init__(self, interval=1.0):
        self.interval = interval
        self.stop = Event()
        self.thread = None
        self.samples = 0
        self.ram_samples = 0
        self.rss_samples = 0
        self.partial_rss_samples = 0
        self.peak = 0
        self.minimum = None
        self.started = monotonic()

    def sample(self):
        try:
            import psutil
        except ImportError:
            return
        ram_ok = rss_ok = False
        try:
            available = psutil.virtual_memory().available
            if type(available) is int and available >= 0:
                self.minimum = available if self.minimum is None else min(self.minimum, available)
                self.ram_samples += 1
                ram_ok = True
        except Exception:
            pass
        try:
            parent = psutil.Process()
            complete = True
            try:
                children = parent.children(recursive=True)
            except Exception:
                children = []
                complete = False
            rss = 0
            for proc in [parent, *children]:
                try:
                    value = proc.memory_info().rss
                    if type(value) is not int or value < 0: raise ValueError('invalid RSS')
                    rss += value
                    rss_ok = True
                except Exception:
                    complete = False
            if rss_ok and complete:
                self.peak = max(self.peak, rss)
                self.rss_samples += 1
            elif rss_ok:
                self.partial_rss_samples += 1
        except Exception:
            pass
        if ram_ok or rss_ok:
            self.samples += 1

    def start(self):
        self.sample()
        def loop():
            while not self.stop.wait(self.interval): self.sample()
        self.thread = Thread(target=loop, daemon=True)
        self.thread.start()

    def finish(self):
        self.stop.set()
        if self.thread is not None and self.thread.ident is not None:
            self.thread.join()
        self.sample()
        return {'sample_count': self.samples, 'sample_interval_seconds': self.interval,
                'ram_sample_count': self.ram_samples, 'rss_sample_count': self.rss_samples,
                'partial_rss_sample_count': self.partial_rss_samples,
                'sampled_peak_tree_rss_bytes': self.peak if self.rss_samples else None,
                'sampled_min_available_ram_bytes': self.minimum}
