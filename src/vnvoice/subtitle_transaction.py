"""Shared rollback boundary for approved subtitle edits (GUI-thread only)."""
from contextlib import contextmanager
from dataclasses import replace
from collections import Counter

@contextmanager
def subtitle_transaction(editor):
    """Restore full editor state if writing, validation or refresh fails."""
    snapshot = editor._editor_snapshot()
    try:
        yield
    except Exception:
        editor._editor_restore(snapshot)
        raise


def plan_mixed(cues, *, additions=(), content=(), timing=(), locked=(), duration_ms=0):
    """Validate an entire selected batch against one snapshot, without mutation.

    A text and timing proposal for the same row is deliberately rejected: its
    acoustic evidence may refer to different text. Existing overlapping cues
    are tolerated only when untouched. No placeholder removal in mixed mode.
    """
    from .cue_alignment import validate_selection
    cues = list(cues)
    protected = set(locked) | {i for i,c in enumerate(cues) if c.karaoke or '\\k' in c.text.lower()}
    texts = {}
    for row,text in content:
        if type(row) is not int or not 0 <= row < len(cues) or row in protected or row in texts or not isinstance(text,str) or not text.strip() or '\\k' in text.lower():
            raise ValueError('Đề xuất nội dung không hợp lệ hoặc được bảo vệ.')
        texts[row] = text
    timing = list(timing)
    if any(type(p.row) is not int or type(p.start_ms) is not int or type(p.end_ms) is not int or p.row in texts for p in timing):
        raise ValueError('Xung đột nội dung và timecode; cần kiểm chứng lại.')
    validate_selection(cues,timing,protected,duration_ms)
    changes = {p.row:p for p in timing}
    result = [replace(c,text=texts[i]) if i in texts else replace(c,start_ms=changes[i].start_ms,end_ms=changes[i].end_ms) if i in changes else replace(c) for i,c in enumerate(cues)]
    new = list(additions)
    for c in new:
        if type(c.start_ms) is not int or type(c.end_ms) is not int or not 0 <= c.start_ms < c.end_ms or (duration_ms > 0 and c.end_ms > duration_ms) or not isinstance(c.text,str) or not c.text.strip():
            raise ValueError('Câu bổ sung không hợp lệ.')
    ordered = sorted([(c,False) for c in result]+[(replace(c),True) for c in new],key=lambda x:(x[0].start_ms,x[0].end_ms))
    max_end = max_added_end = -1
    for c,added in ordered:
        if (added and max_end > c.start_ms) or max_added_end > c.start_ms:
            raise ValueError('Câu bổ sung chồng lấn đề xuất khác.')
        max_end = max(max_end,c.end_ms)
        if added: max_added_end=max(max_added_end,c.end_ms)
    key=lambda c:(c.start_ms,c.end_ms,c.text)
    old_counts=Counter(map(key,cues)); new_counts=Counter(key(c) for c,_ in ordered)
    if any(n>1 and n>old_counts[k] for k,n in new_counts.items()):
        raise ValueError('Đề xuất tạo câu trùng.')
    return [c for c,_ in ordered]
