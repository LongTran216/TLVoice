"""Pure, conservative approval planning for text-only AI proposals."""

PRESETS = {'Nhanh': (4, 6), 'Cân bằng': (40, 8), 'Chuyên sâu': (100, 12)}


def plan_approved(cues, suggestions, approved, locked=()):
    """Return row/replacement pairs; never mutate original cues or timing."""
    approved, locked = set(approved), set(locked)
    seen, result = set(), {}
    for item in suggestions:
        if not isinstance(item, dict): continue
        i = item.get('id')
        if type(i) is not int or i not in approved or not 1 <= i <= len(cues): continue
        row = i - 1
        if i in seen:
            result.pop(row, None); continue
        seen.add(i)
        cue = cues[row]
        if row in locked or cue.speaker or cue.karaoke: continue
        if (item.get('start_ms'), item.get('end_ms')) != (cue.start_ms, cue.end_ms): continue
        q, r = item.get('quote'), item.get('replacement')
        if not all(isinstance(v, str) and 0 < len(v.strip()) <= 300 for v in (q, r)): continue
        if q == r or cue.text.count(q) != 1: continue
        text = cue.text.replace(q, r, 1)
        if text.strip(): result[row] = text
    return sorted(result.items())
