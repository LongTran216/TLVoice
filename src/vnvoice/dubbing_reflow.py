"""Bounded audio-only scheduling. Never mutate source subtitles."""
from dataclasses import replace
import math


def reflow(cues, lengths, end_ms, *, max_shift_ms=350, limit=3.0):
    """Minimize peak required tempo (down to 1.3x), within a fixed shift window.

    Feasibility is monotone in tempo; each pass is linear. If the cap is
    infeasible, preserve the original schedule for explicit failure reporting.
    """
    if not cues or len(cues) != len(lengths) or max_shift_ms < 0 or not math.isfinite(limit) or limit < 1:
        return list(cues)
    starts = [c.start_ms for c in cues]
    if any(not math.isfinite(x) or x <= 0 for x in lengths) or starts != sorted(starts) or starts[0] < 0 or starts[-1] >= end_ms:
        return list(cues)
    slots = [b-a for a,b in zip(starts, starts[1:]+[end_ms])]
    peak = max((length/slot if slot>0 else math.inf for length,slot in zip(lengths,slots)))
    floor = min(1.3,limit)
    if peak <= floor:
        return list(cues)
    low = [max(0,s-max_shift_ms) for s in starts]
    upper = [min(end_ms-1,s+max_shift_ms) for s in starts]
    def schedule(speed):
        need = [max(1,math.ceil(length/speed)) for length in lengths]
        high = upper.copy()
        high[-1] = min(high[-1],end_ms-need[-1])
        for i in range(len(starts)-2,-1,-1):
            high[i] = min(high[i],high[i+1]-need[i])
        if any(a>b for a,b in zip(low,high)):
            return None
        selected=[]
        for i,s in enumerate(starts):
            earliest=max(low[i],selected[-1]+need[i-1] if i else 0)
            if earliest>high[i]: return None
            selected.append(max(earliest,min(s,high[i])))
        return selected
    hi=min(limit,peak)
    best=schedule(hi)
    if best is None: return list(cues)
    lo=floor
    preferred=schedule(lo)
    if preferred is not None: best=preferred
    else:
        for _ in range(12):
            mid=(lo+hi)/2
            candidate=schedule(mid)
            if candidate is None: lo=mid
            else: hi=mid; best=candidate
        # A little margin for measured FFmpeg durations, while preserving
        # an improvement over nominal timing and never exceeding the cap.
        margin=min(limit,peak,hi*1.02)
        best=schedule(margin) or best
    return [replace(c,start_ms=s,end_ms=max(c.end_ms,s+1)) for c,s in zip(cues,best)]
