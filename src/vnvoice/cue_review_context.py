"""Bounded context for content review; never expand the edited cue itself."""
from .asr_word_evidence import finite_number, valid_word_evidence


def context_windows(cues, regions, padding=350):
    """Allocate at most half of each free gap to each adjacent cue.

    Overlapping cues get no context on the affected edge. Unordered rows
    are mapped by original row index after chronological sorting.
    All cues, including locked/unselected ones, are barriers.
    """
    order = sorted(range(len(cues)), key=lambda i: (cues[i].start_ms, cues[i].end_ms, i))
    positions = {row: pos for pos, row in enumerate(order)}
    bounds = [(cues[i].start_ms, cues[i].end_ms) for i in order]
    result = {}
    # Prefix maximum handles an earlier long cue covering a shorter one.
    ends = []
    for _, end in bounds:
        ends.append(max(end, ends[-1] if ends else 0))
    for row, a, b in regions:
        i = positions.get(row)
        if i is None or bounds[i] != (a, b):
            continue
        left = max(0, a - padding, (ends[i-1]+a+1)//2 if i else 0)
        right = min(b+padding, (b+bounds[i+1][0])//2 if i+1<len(bounds) else b+padding)
        result[row] = (min(a,left),max(b,right))
    return result


def core_text(rows, start_ms, end_ms):
    """Select only supported text inside the original cue, fail closed on ambiguity."""
    if not (finite_number(start_ms) and finite_number(end_ms) and 0 <= start_ms < end_ms):
        return ''
    a, b = start_ms / 1000, end_ms / 1000
    parts = []
    previous_end = a
    # Reject non-finite timestamps before sorting/filtering: NaN cannot
    # establish that a segment is outside the target cue.
    try:
        rows = list(rows)
    except TypeError:
        return ''
    if any(not (finite_number(getattr(r,'start',None))
                and finite_number(getattr(r,'end',None))
                and 0 <= r.start < r.end) for r in rows):
        return ''
    for row in sorted(rows, key=lambda r:r.start):
        if row.end <= a or row.start >= b:
            continue
        scores = (getattr(row,'avg_logprob',0), getattr(row,'no_speech_prob',0))
        if (not all(finite_number(x) for x in scores)
                or row.start>=row.end or scores[0]<-1 or scores[1]>=.6
                or max(a,row.start)<previous_end):
            return ''
        previous_end = min(b,row.end)
        # Validate before iterating: malformed containers and tokens are
        # unknown evidence, not an exception or a valid segment-only view.
        if not valid_word_evidence(row, require_probability=False):
            return ''
        words = list(getattr(row,'words',None) or [])
        if a <= row.start and row.end <= b and all(a<=w.start<w.end<=b for w in words):
            parts.append(row.text.strip()); continue
        if not words:
            return ''
        # Never splice through a word or reconstruct from incomplete tokens.
        if any(w.start<a<w.end or w.start<b<w.end for w in words):
            return ''
        inside = [w for w in words if a<=w.start<w.end<=b]
        if inside:
            parts.append(''.join(w.word for w in inside).strip())
    # Decoder segmentation must not invent a space between Han characters.
    # Preserve Latin word boundaries and numeric fragments.
    from .recognition_agreement import joined_text
    from types import SimpleNamespace
    return joined_text(SimpleNamespace(text=p) for p in parts if p)
