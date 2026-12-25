"""Overlap-aware diarization error with explicit shared speaker mapping.
No automatic permutation, collar or unscored regions. Times are milliseconds.
"""
from collections import Counter, defaultdict


def diarization_error(reference, prediction):
    from .acceptance_metrics import validate_interval
    events = defaultdict(list)
    for side, segments in enumerate((reference, prediction)):
        if not isinstance(segments, (list, tuple)):
            raise ValueError('Danh sách phân vai không hợp lệ')
        for segment in segments:
            a, b = validate_interval(segment)
            label = segment.get('speaker')
            if not (isinstance(label, str) and label.strip()):
                raise ValueError('Khoảng phân vai không hợp lệ')
            events[a].append((side, label, 1))
            events[b].append((side, label, -1))
    active = [Counter(), Counter()]
    previous = 0
    total = miss = false = confusion = 0
    for t, changes in sorted(events.items()):
        dt = t - previous
        r, p = (set(c) for c in active)
        total += dt * len(r)
        miss += dt * max(0, len(r)-len(p))
        false += dt * max(0, len(p)-len(r))
        confusion += dt * (min(len(r), len(p))-len(r & p))
        for side, label, delta in changes:
            active[side][label] += delta
            if not active[side][label]: del active[side][label]
        previous = t
    return dict(reference_speaker_ms=total, missed_ms=miss, false_alarm_ms=false,
                confusion_ms=confusion, der=(miss+false+confusion)/total if total else None,
                scope='Shared speaker labels, zero collar, overlap included; no permutation optimization')
