"""Bounded geometry-based admission; no speech classification or extra inference."""
from bisect import bisect_left
from .dialogue_recovery import is_placeholder


def select_targets(windows, cues, max_ms, max_windows=12):
    if max_ms < 100 or max_windows <= 0:
        return ()
    edges = sorted({t for c in cues if c.text.strip() and not is_placeholder(c)
                    for t in (c.start_ms, c.end_ms)})
    def edge(p):
        a,b=p
        i=bisect_left(edges,a-350)
        return b-a <= 700 and i<len(edges) and edges[i]<=b+350
    # Ignore malformed and sub-minimum windows before budget accounting.
    valid = sorted({tuple(p) for p in windows
                    if isinstance(p, (tuple, list)) and len(p) == 2
                    and all(type(t) is int for t in p) and 0 <= p[0] <= p[1]-100})
    # Merge actual overlaps, not touching decoder partitions.
    disjoint = []
    for a,b in valid:
        if disjoint and a < disjoint[-1][1]:
            disjoint[-1] = (disjoint[-1][0], max(b, disjoint[-1][1]))
        else:
            disjoint.append((a,b))
    from .dialogue_recovery import split_ranges
    ranked=sorted(split_ranges(disjoint, minimum=100),key=lambda p:(-(p[1]-p[0]),p[0]))
    chosen=[]; remaining=max_ms
    # Reserve one short boundary candidate when competing with long gaps.
    # Keep the ordinary longest-first route when everything fits.
    if (len(ranked)>max_windows or sum(b-a for a,b in ranked)>max_ms) and max_windows>1:
        short=next((p for p in ranked if edge(p) and p[1]-p[0]<=max_ms//5),None)
        if short is not None and any(not edge(p) for p in ranked):
            chosen.append(short); remaining-=short[1]-short[0]
    # Prefer complete short boundary windows over a second long partial
    # window, but reserve at most one fifth of the total budget for them.
    if chosen:
        reserve=max_ms//5-sum(b-a for a,b in chosen)
        for a,b in sorted(ranked,key=lambda p:(p[1]-p[0],p[0])):
            if len(chosen)>=max_windows-1 or reserve<100: break
            if (a,b) not in chosen and edge((a,b)) and b-a<=reserve:
                chosen.append((a,b)); remaining-=b-a; reserve-=b-a
    for a,b in ranked:
        if remaining<100 or len(chosen)>=max_windows: break
        if (a,b) in chosen: continue
        end=min(b,a+remaining)
        # Do not strand a residual shorter than the next planner's minimum.
        if 0<b-end<100: end=b-100
        if end-a>=100:
            chosen.append((a,end)); remaining-=end-a
    return tuple(sorted(chosen))

def pending_targets(gaps, cues, duration, attempted=()):
    """Exact target geometry shared by bounded and mixed automatic recovery.

    Only decoder context may extend outside a target; attempted history is
    subtracted before admission, never padded back into targets.
    """
    from .dialogue_recovery import candidate_windows
    from .interval_geometry import residual_groups
    from .speech_first import union
    residual=[piece for _,pieces in residual_groups(gaps,union(attempted),1)
              for piece in pieces]
    return candidate_windows(cues,residual,duration,pad=0,minimum=100)
