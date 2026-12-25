"""Bounded, guarded undo/redo for committed subtitle editing operations."""
from dataclasses import dataclass
from functools import wraps

@dataclass
class Snapshot:
    context: tuple
    signature: tuple
    payload: object
    selection: int = -1
    cost: int = 0

class EditorHistory:
    def __init__(self, limit=30, budget=150_000):
        self.limit, self.budget = limit, budget
        self.past, self.future = [], []
    def clear(self):
        self.past.clear(); self.future.clear()
    @staticmethod
    def matches(a, b):
        return a.context == b.context and a.signature == b.signature
    def record(self, before, after):
        if self.matches(before, after): return False
        if self.past and not self.matches(self.past[-1][1], before): self.clear()
        self.future.clear()
        if before.context != after.context or before.cost + after.cost > self.budget:
            self.clear(); return False
        self.past.append((before, after))
        while len(self.past) > self.limit or sum(a.cost+b.cost for a,b in self.past) > self.budget:
            self.past.pop(0)
        return True
    def replay(self, current, apply, redo=False):
        source, target = (self.future, self.past) if redo else (self.past, self.future)
        if not source: return False
        before, after = source[-1]
        expected, destination = (before, after) if redo else (after, before)
        if not self.matches(current, expected):
            self.clear(); return False
        apply(destination)
        target.append(source.pop())
        return True

def committed_edit(method):
    """Record one user operation, including a batch, after it finishes."""
    @wraps(method)
    def wrapped(self, *args, **kwargs):
        if getattr(self, '_editor_history_depth', 0): return method(self,*args,**kwargs)
        history = getattr(self, '_editor_history', None)
        if history is None: return method(self,*args,**kwargs)
        before = self._editor_snapshot()
        self._editor_history_depth = 1
        try:
            return method(self,*args,**kwargs)
        finally:
            self._editor_history_depth = 0
            after = self._editor_snapshot()
            if history.record(before, after): self._video_autosave_session()
    return wrapped
