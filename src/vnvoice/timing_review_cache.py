"""Snapshot-bound pending timing proposals; never an approval or an edit."""
from .completion_checkpoint import _read, _write, valid_timing
from .cue_alignment import TimingProposal, validate_selection


def _decode(data, key, cues, locked, duration):
    if not isinstance(data, dict) or not valid_timing(data.get('summary'), key):
        return None
    rows, metrics, summary = data.get('rows'), data.get('metrics'), data['summary']
    if not isinstance(rows,list) or not isinstance(metrics,dict) or len(rows)!=summary['proposed'] or len(rows)>len(cues):
        return None
    try:
        if any(not isinstance(r,list) or len(r)!=3 or any(type(v) is not int for v in r) for r in rows): return None
        proposals=[TimingProposal(*r) for r in rows]
        protected=set(locked)|{i for i,c in enumerate(cues) if '\\k' in c.text.lower()}
        validate_selection(cues,proposals,protected,duration)
        for k in ('near_rows','guided_rows','boundary_rows'):
            vals=metrics.get(k,[])
            if not isinstance(vals,list) or any(type(i) is not int or not 0<=i<len(cues) for i in vals): return None
        for k in ('unchanged','no_evidence','ambiguous','conflict','protected','exact','near'):
            if type(metrics.get(k)) is not int or metrics[k]!=summary[k]: return None
        if metrics.get('mode')=='global_offset' and type(metrics.get('estimated_offset_ms')) is not int: return None
        if metrics.get('mode')=='global_drift' and type(metrics.get('drift_ms_per_min')) is not int: return None
        return proposals,metrics,summary
    except (ValueError,TypeError,IndexError): return None


def save_review(root,key,cues,locked,duration,proposals,metrics,summary):
    data=dict(rows=[[p.row,p.start_ms,p.end_ms] for p in proposals],metrics=metrics,summary=summary)
    return _decode(data,key,cues,locked,duration) is not None and _write(root,'timing_review_v1',key,data)


def restore_review(root,key,cues,locked,duration):
    return _decode(_read(root,'timing_review_v1',key),key,cues,locked,duration)
