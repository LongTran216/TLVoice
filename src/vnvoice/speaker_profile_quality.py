"""Reference suggestions and conservative profile diagnostics (not identity proof)."""
from collections import defaultdict
import numpy as np


def suggested_samples(report, *, per_label=4, exclude=(), minimum=2):
    rows=report['rows']; ordered=sorted(rows,key=lambda r:r['start_ms'])
    overlap=set(); end=-1; previous=None
    for r in ordered:
        if r['start_ms']<end: overlap.update((previous,r['row']))
        if r['end_ms']>end: end=r['end_ms']; previous=r['row']
    groups=defaultdict(list)
    excluded=set(exclude)
    for r in rows:
        label=str(r.get('label') or '').strip()
        if r['row'] in excluded or not label or label.casefold() in {'nam','nữ','male','female','unknown','chưa rõ','chưa xác định'} or r.get('group')=='unknown' or r.get('reason') or r['row'] in overlap or r['end_ms']-r['start_ms']<1000: continue
        groups[label].append(r)
    return {label:[r['row'] for r in sorted(rs,key=lambda r:(not r.get('locked',False),abs(min(3000,r['end_ms']-r['start_ms'])-3000),r['row']))[:max(0,min(12,int(per_label)))]] for label,rs in groups.items() if len(rs)>=minimum}


def diagnose(entries, threshold=.88):
    """Entries are (row, normalized vector or None, PCM fingerprint or None)."""
    valid=[(i,v,fp) for i,v,fp in entries if v is not None]
    missing=[i for i,v,fp in entries if v is None]
    duplicates=[i for i,v,fp in valid if sum(other==fp for _,_,other in valid)>1]
    conflicts=[]
    for j,(i,v,fp) in enumerate(valid):
        for k,w,g in valid[j+1:]:
            if fp!=g and (v.shape!=w.shape or float(v@w)<threshold): conflicts.append([i,k])
    return {'missing_rows':missing,'duplicate_rows':duplicates,'conflicting_pairs':conflicts,'unique_samples':len({fp for _,_,fp in valid})}
