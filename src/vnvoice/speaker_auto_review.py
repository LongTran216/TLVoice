"""Budgeted acoustic review candidates; ranking is not identity evidence."""


def candidates(report, anchors=(), *, limit=128):
    rows=report['rows']; excluded=set(anchors)
    ordered=sorted((r['start_ms'],r['end_ms'],r['row']) for r in rows)
    overlap=set(); max_end=-1; max_row=None
    for a,b,i in ordered:
        if a<max_end: overlap.update((i,max_row))
        if b>max_end: max_end,max_row=b,i
    reasons={'identity_rival':0,'competing_speakers':0,'identity_mismatch':0,'conflicting_voice':0,'identity_missing_rival':1,'weak_model':2}
    eligible=[r for r in rows if not r['locked'] and r['row'] not in excluded and r['row'] not in overlap and r['end_ms']-r['start_ms']>=1000]
    eligible.sort(key=lambda r:(reasons.get(r.get('reason'), 3 if r['group']=='unknown' else 4),-min(3000,r['end_ms']-r['start_ms']),r['row']))
    # Round-robin among labels within each priority prevents one dominant speaker taking all slots.
    buckets={}
    from collections import deque
    for r in eligible:
        p=reasons.get(r.get('reason'),3 if r['group']=='unknown' else 4)
        buckets.setdefault(p,{}).setdefault(r['label'],deque()).append(r['row'])
    result=[]; limit=max(0,min(256,int(limit)))
    for p in sorted(buckets):
        active=deque(buckets[p].values())
        while active and len(result)<limit:
            q=active.popleft();result.append(q.popleft())
            if q:active.append(q)
        if len(result)>=limit:break
    return result
