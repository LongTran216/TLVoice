"""Bounded, read-only planning for structural subtitle repairs (not speech alignment)."""
from dataclasses import dataclass, replace
from .cue_alignment import TimingProposal, propose_small_overlap_repairs


@dataclass(frozen=True)
class Repair:
    timing: TimingProposal
    reasons: tuple[str, ...]


def plan_repairs(cues, locked=(), *, duration_ms=0, include_bounds=True):
    """Only shorten ends; never reorder, delete, invent speech or change text.

    Preserve protected rows and their overlap boundaries. A small source-end
    overrun can be clipped independently of the presence of other warnings.
    """
    cues = list(cues)
    protected = set(locked) | {i for i,c in enumerate(cues)
                              if getattr(c, 'karaoke', False) or '\\k' in c.text.lower()}
    overlap = {p.row: p.end_ms for p in propose_small_overlap_repairs(cues, protected)}
    result = []
    for i,c in enumerate(cues):
        if i in protected or not 0 <= c.start_ms < c.end_ms:
            continue
        end = overlap.get(i, c.end_ms)
        reasons = ['chồng lấn nhỏ'] if end != c.end_ms else []
        if include_bounds and duration_ms > 0 and 0 < end-duration_ms <= 250 and duration_ms-c.start_ms >= 500:
            end = duration_ms
            reasons.append('vượt cuối video')
        if end != c.end_ms and (duration_ms <= 0 or end <= duration_ms):
            result.append(Repair(TimingProposal(i,c.start_ms,end),tuple(reasons)))
    return result


def preview_repairs(cues, repairs):
    """Pure preview, preserves all non-timing fields."""
    changes = {r.timing.row:r.timing for r in repairs}
    return [replace(c,end_ms=changes[i].end_ms) if i in changes else c
            for i,c in enumerate(cues)]
