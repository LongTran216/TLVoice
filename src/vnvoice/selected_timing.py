"""Tighten only proven digital-zero outer edges of new review proposals.

No threshold-based silence, no phoneme inference, no text or existing-cue edit.
Keep all nonzero sample cells, retain at least a 100ms native envelope.
"""
from dataclasses import replace
from .speech_first import check

def evidence_bound_keys(cues, deep):
    """Protect geometry referenced by content conflict and verified receipts."""
    from .verified_strategy_memory import cue_key
    hashes={k for item in deep.get('verified_strategy_candidates',[]) for k in item.get('keys',[])}
    conflict=deep.get('conflict_verification') or {}
    intervals={(item.get('start_ms'),item.get('end_ms'))
               for group in ('replacement_proposals','examples') for item in conflict.get(group,[])}
    return {(c.start_ms,c.end_ms,c.text) for c in cues
            if cue_key(c) in hashes or (c.start_ms,c.end_ms) in intervals}

def tighten_proposals(stream,cues,*,protected=(),cancel=None,min_padding_ms=100):
    import numpy as np
    from .dialogue_recovery import _pcm
    key=lambda c:(c.start_ms,c.end_ms,c.text)
    protected=set(protected)
    result=[];changes={}
    for c in cues:
        check(cancel)
        a,b=c.start_ms,c.end_ms
        if key(c) in protected or not 0<=a<b<=stream.getnframes()//16 or b-a>25000:
            result.append(c);continue
        # One bounded read per proposal; inspect exactly representable PCM.
        raw=_pcm(stream,a*16,b*16)
        nonzero=np.flatnonzero(raw)
        if not len(nonzero):
            result.append(c);continue  # existing candidate policy owns rejection
        first=a+int(nonzero[0])//16
        last=a+(int(nonzero[-1])+16)//16
        left=first if first-a>=min_padding_ms else a
        right=last if b-last>=min_padding_ms else b
        if right-left<100 or (left,right)==(a,b):
            result.append(c);continue
        new=replace(c,start_ms=left,end_ms=right)
        changes[key(c)]=key(new)
        result.append(new)
    check(cancel)
    return result,changes

def report_changes(changes):
    return dict(adjusted=len(changes),
                trimmed_ms=sum((old[1]-old[0])-(new[1]-new[0]) for old,new in changes.items()),
                edges=[dict(old_start=a,old_end=b,new_start=n[0],new_end=n[1]) for (a,b,_),n in changes.items()])
