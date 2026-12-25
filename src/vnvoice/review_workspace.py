"""Shared, bounded subtitle review selection; no Qt dependency."""
from dataclasses import dataclass

@dataclass(frozen=True)
class ReviewRow:
    start_ms: int
    end_ms: int
    before: str
    after: str
    warning: str = ''
    kind: str = ''
    alternative: str = ''


def selection(rows, mode):
    if mode == 'all': return set(range(len(rows)))
    if mode == 'safe': return {i for i, row in enumerate(rows) if not row.warning}
    if mode == 'none': return set()
    raise ValueError('Chế độ chọn không hợp lệ')


def summary(rows, selected):
    selected = set(selected)
    if any(type(i) is not int or not 0 <= i < len(rows) for i in selected):
        raise ValueError('Lựa chọn không hợp lệ')
    return len(selected), sum(bool(rows[i].warning) for i in selected), sum(bool(r.warning) for r in rows)


def preferred_selection(rows, validator, priorities=None, max_checks=128):
    """Conservative greedy selection, not an accuracy estimate or global optimum.
    Never select warned rows; validate the full set against the actual snapshot.
    Bound fallback checks for large conflicting collections.
    """
    if priorities is None:
        priorities = {}
    candidates = sorted(selection(rows, 'safe'),
                        key=lambda i: (-priorities.get(i, 0), rows[i].start_ms, i))
    if not candidates:
        return set(), False
    def valid(indices):
        try:
            validator(sorted(indices))
            return True
        except (ValueError, TypeError, IndexError):
            return False
    if valid(candidates):
        return set(candidates), False
    chosen = set()
    for i in candidates[:max_checks]:
        trial = chosen | {i}
        if valid(trial):
            chosen = trial
    return chosen, len(candidates) > max_checks
