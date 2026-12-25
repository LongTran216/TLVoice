"""RC661: advisory gap attribution from exact, reviewed timing candidates.
Never treats VAD wings or fuzzy text as evidence of existing words.
"""
from bisect import bisect_right
from .speech_first import union


def boundary_summary(gaps, cues, proposals, metrics, words):
    if gaps is None:
        return None
    # Only exact candidates; VAD-adjusted and guided candidates are near.
    if 'near_rows' not in metrics:
        return None
    near = set(metrics['near_rows'])
    wings = []
    for p in proposals:
        if p.row in near or not 0 <= p.row < len(cues):
            continue
        c = cues[p.row]
        if getattr(c, 'karaoke', False):
            continue
        if p.start_ms < c.start_ms:
            wings.append((p.start_ms, min(p.end_ms, c.start_ms)))
        if p.end_ms > c.end_ms:
            wings.append((max(p.start_ms, c.end_ms), p.end_ms))
    # Count only actual word intervals, not silence between words.
    word_spans = union([(w.start_ms, w.end_ms) for w in words
                        if w.text.strip() and 0 <= w.start_ms < w.end_ms])
    wings = union(wings)
    hits = []
    i = j = 0
    while i < len(wings) and j < len(word_spans):
        a,b = wings[i]; x,y = word_spans[j]
        if max(a,x) < min(b,y): hits.append((max(a,x),min(b,y)))
        if b <= y: i += 1
        else: j += 1
    starts = [a for a,b in hits]
    ends = [b for a,b in hits]
    full = partial = covered = 0
    for a,b in gaps:
        if b <= a: continue
        j = bisect_right(ends,a)
        ms = 0
        while j < len(hits) and starts[j] < b:
            ms += max(0,min(b,ends[j])-max(a,starts[j])); j += 1
        covered += ms
        if ms == b-a: full += 1
        elif ms: partial += 1
    return dict(full=full,partial=partial,covered_ms=covered,total=len(gaps),
                total_ms=sum(max(0,b-a) for a,b in gaps))


def valid_boundary(data):
    keys=('full','partial','covered_ms','total','total_ms')
    return (isinstance(data,dict) and all(type(data.get(k)) is int and data[k]>=0 for k in keys)
            and data['full']+data['partial']<=data['total'] and data['covered_ms']<=data['total_ms'])
