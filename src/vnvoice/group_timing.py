"""Atomic selected-cue timing plans, without Qt or mutation of input records."""
from dataclasses import replace


def plan_shift(records, selected, offset, duration=0, locked=()):
    selected = set(selected)
    if not selected or not selected <= set(range(len(records))):
        raise ValueError('Chọn các câu hợp lệ trước khi dời.')
    if selected.intersection(locked):
        raise ValueError('Có câu đã khóa vai; hãy mở khóa trước khi dời.')
    updated = []
    for i, r in enumerate(records):
        if i in selected:
            r = replace(r, start_ms=r.start_ms+offset, end_ms=r.end_ms+offset)
            if not 0 <= r.start_ms < r.end_ms or (duration > 0 and r.end_ms > duration):
                raise ValueError('Dời câu vượt giới hạn video.')
        updated.append(r)
    # Keep chronological row order and one-to-one bilingual / speaker metadata.
    order = lambda rows: sorted(range(len(rows)), key=lambda i: (rows[i].start_ms, rows[i].end_ms, i))
    if order(records) != order(updated):
        raise ValueError('Dời câu làm thay đổi thứ tự lời thoại; hãy giảm mức dời.')
    # Only reject newly introduced or worsened overlap between selected and stationary cues.
    def overlap(a,b):
        return max(0, min(a.end_ms,b.end_ms)-max(a.start_ms,b.start_ms))
    stationary = set(range(len(records))) - selected
    for i in selected:
        for j in stationary:
            if overlap(updated[i],updated[j]) > overlap(records[i],records[j]):
                raise ValueError(f'Dời câu {i+1} gây chồng lấn với câu {j+1}.')
    return tuple(updated)
