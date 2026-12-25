"""Plan once over the whole timeline, then split disjoint review windows."""
from .cue_review_context import context_windows
from .subtitle_deep_review import plan_review


def partition(windows, count=32, budget_ms=120000):
    groups=[]
    used=0
    for i,(a,b) in enumerate(windows):
        cost=b-a
        if not 0<cost<=budget_ms or count<1:
            raise ValueError('Ngân sách kiểm chứng không hợp lệ.')
        if not groups or i-groups[-1][0]>=count or used+cost>budget_ms:
            groups.append([i,i])
            used=0
        groups[-1][1]=i+1
        used+=cost
    return [tuple(pair) for pair in groups]


def plan_session(cues, spans, duration, locked, previous, selected, *, confirmation=False):
    selected=set(selected)
    if any(type(i) is not int or not 0<=i<len(cues) for i in selected):
        raise ValueError('Dòng kiểm chứng không còn hợp lệ.')
    # A previous difference is still a proposal, not an accepted edit.
    # Replay its original acoustic checkpoint when possible.
    matched={i for i in selected if previous.get(i)=='match'}
    skip=matched | (set(range(len(cues)))-selected)
    plan=plan_review(cues,spans,duration,locked,skip,limit=len(selected),budget_ms=duration+350)
    regions=plan['regions']
    bounds=context_windows(cues, regions)
    groups=partition([bounds[i] for i,_,_ in regions],budget_ms=60000 if confirmation else 120000)
    return dict(plan,bounds=bounds,groups=groups,matched=len(matched),
                excluded=len(selected)-len(matched)-len(regions))


def occupied_row(cues, position, duration):
    """Reroute a click on speech to the same cue review as a table selection."""
    from .dialogue_recovery import is_placeholder
    if not 0<=position<duration:
        raise ValueError('Vị trí nằm ngoài video.')
    found=None
    for i,c in enumerate(cues):
        if c.start_ms<=position<c.end_ms and c.text.strip() and not is_placeholder(c):
            if found is not None:
                raise ValueError('Điểm này có nhiều câu chồng lấn. Kiểm tra timecode trước.')
            found=i
    return found
