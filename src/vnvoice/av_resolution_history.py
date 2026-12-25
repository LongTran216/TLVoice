"""One guarded undo in the current application session; no media stored."""
from dataclasses import dataclass


@dataclass(frozen=True)
class ResolutionHistory:
    source: str
    signature: tuple
    state: tuple
    locked: frozenset
    bindings: tuple
    inverse: tuple

    @classmethod
    def capture(cls, source, signature, state, locked, bindings, report, changes):
        inverse = tuple((i, report['rows'][i]['label']) for i, _ in changes)
        if not inverse or len({i for i, _ in inverse}) != len(inverse):
            raise ValueError('Không có giao dịch hợp lệ.')
        return cls(source, tuple(signature), state, frozenset(locked), tuple(sorted(bindings.items())), inverse)

    def restore(self, source, signature, state, locked, bindings):
        if (source, tuple(signature), state, frozenset(locked), tuple(sorted(bindings.items()))) != (self.source, self.signature, self.state, self.locked, self.bindings):
            raise ValueError('Nguồn, phụ đề, khóa hoặc giọng đã thay đổi; không thể hoàn tác an toàn.')
        return list(self.inverse)
