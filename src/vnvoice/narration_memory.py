"""Conservative RSS growth guard for isolated audiobook workers only."""
from .tts_memory import TTSMemoryPause

MIB = 1024**2

class NarrationMemoryGuard:
    """Sample only newly committed chunks, not replayed cache entries.

    Warm-up excludes first four samples. RSS growth is a pressure signal,
    not a diagnosis of a leak. Missing telemetry resets the streak.
    """
    def __init__(self, snapshot=None):
        if snapshot is None:
            from .resource_runtime import memory_snapshot
            snapshot = memory_snapshot
        self.snapshot = snapshot
        self.samples = 0
        self.baseline = None
        self.streak = 0

    def checkpoint(self):
        s = self.snapshot()
        if not s or s.get('rss') is None or s.get('available') is None:
            self.streak = 0
            return
        rss, available = s['rss'], s['available']
        self.samples += 1
        if self.samples <= 4:
            self.baseline = rss
            return
        if rss < self.baseline:
            self.baseline = rss
        growth = rss - self.baseline
        # Don't restart a warm model just because it occupies substantial RAM.
        pressured = available < 3*1024*MIB and growth >= max(512*MIB, self.baseline*.20)
        self.streak = self.streak + 1 if pressured else 0
        if self.streak >= 3:
            raise TTSMemoryPause(f'Worker tăng RSS {growth/MIB:.0f} MiB liên tiếp, RAM còn {available/MIB:.0f} MiB; đã lưu đoạn, cần khởi động lại từ checkpoint.')
