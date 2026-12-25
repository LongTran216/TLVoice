"""Display only a preset whose applied controls still match; never apply on sync."""
class PresetDisplay:
    def __init__(self, combo, readers, signals):
        self.combo = combo
        self.readers = tuple(readers)
        self.applied = None
        self.busy = False
        for signal in signals:
            signal.connect(self.sync)
        self.sync()

    def snapshot(self):
        return tuple(read() for read in self.readers)

    def sync(self, *_):
        if self.busy:
            return
        key = ''
        if self.applied is not None:
            candidate, state = self.applied
            if self.snapshot() == state:
                key = candidate
        self.combo.setCurrentIndex(self.combo.findData(key))

    def activate(self, key, apply):
        if not key:
            self.sync()
            return False
        self.busy = True
        try:
            if not apply(key):
                return False
            self.applied = (key, self.snapshot())
            return True
        finally:
            self.busy = False
            self.sync()
