"""Read-only comparison of cached word timestamps and validated speech activity.
Absence of VAD activity is a review signal, not proof of hallucination.
"""
from bisect import bisect_right
from math import isfinite

def audit_words(words, spans, duration_ms):
    if spans is None or words is None or not isinstance(duration_ms, (int, float)) or isinstance(duration_ms, bool) or not isfinite(duration_ms) or duration_ms < 0:
        return None
    starts, ends, cumulative = [], [], [0]
    for span in spans:
        if not isinstance(span, (tuple, list)) or len(span) != 2:
            return None
        a,b = span
        if not all(isinstance(v, (int, float)) and not isinstance(v, bool) and isfinite(v) for v in (a,b)):
            return None
        if not (0 <= a < b <= duration_ms) or (ends and a < ends[-1]):
            return None
        starts.append(a); ends.append(b)
        cumulative.append(cumulative[-1]+b-a)
    def integral(t):
        i=bisect_right(ends,t)
        return cumulative[i]+(max(0,min(t,ends[i])-starts[i]) if i<len(starts) else 0)
    total=unsupported=partial=invalid=0
    examples=[]
    for w in words:
        a,b=w.start_ms,w.end_ms
        if not isinstance(a,(int,float)) or not isinstance(b,(int,float)) or not isfinite(a) or not isfinite(b) or not 0 <= a < b <= duration_ms:
            invalid+=1
            continue
        if not w.text.strip():
            continue
        total+=1
        covered=integral(b)-integral(a)
        if b-a >= 100 and covered == 0:
            unsupported+=1
            if len(examples)<40: examples.append((a,b,w.text))
        elif b-a >= 100 and covered < (b-a)*.5:
            partial+=1
    return dict(total=total, unsupported=unsupported, partial=partial, invalid=invalid, examples=examples)
