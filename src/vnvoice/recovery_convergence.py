"""Exact residual accounting for the automatic recall pipeline.

Coverage is geometry only; no transcript accuracy or completion claim.
"""
import math
from collections import Counter
from .interval_geometry import union, subtract, OccupiedIndex

RATE=16000
MIN_REVIEW=1280
LIMIT=256

def sample_bounds(a,b):
    if not all(type(x) in (int,float) and 0<=x<=2**53/RATE for x in (a,b)) or not a<b:return None
    lo,hi=round(a*RATE),round(b*RATE)
    return (lo,hi) if hi>lo else None

def intervals(rows, *, cues=False):
    out=[]
    for r in rows:
        if not isinstance(getattr(r,'text',None),str) or not r.text.strip():continue
        if cues:
            if r.text.strip()=='Phụ đề mới' and not getattr(r,'speaker','') and not getattr(r,'karaoke',False):continue
            a,b=getattr(r,'start_ms',None),getattr(r,'end_ms',None)
            if type(a) is int and type(b) is int and 0<=a<b:out.append((a*16,b*16))
        else:
            pair=sample_bounds(getattr(r,'start',None),getattr(r,'end',None))
            if pair:out.append(pair)
    return union(out)

def clean_spans(spans):
    return union((int(a),int(b)) for a,b in spans or () if 0<=a<b)

def sample_count(items):
    return sum(b-a for a,b in items)

def covered_window(index,lo,hi):
    """Full containment in union of occupied sample intervals."""
    pair=sample_bounds(lo,hi)
    return bool(pair and any(a<=pair[0] and b>=pair[1] for a,b in index.visible(*pair)))

def merge_pending(items,check=lambda:None):
    """Merge exact time windows before budget selection, not approximate matches.

    Preserve alternate views, as well as the presence of a discovery request.
    """
    groups={}; duplicates=0
    for lo,hi,views in items:
        check()
        key=(lo,hi)
        if key not in groups:groups[key]=[[],False]
        else:duplicates+=1
        g=groups[key]
        if views:g[0].extend(views)
        else:g[1]=True
    return [(lo,hi,v,discovery) for (lo,hi),(v,discovery) in groups.items()],duplicates

def remaining_records(lo,hi,accepted,*,reason,spans=None,cues=False,occupied_samples=None):
    """Repartition only the exact accepted window; do not copy text to tails.

    No clipping or inferred text/timecodes. Short residuals remain visible in
    the final convergence map; >=80ms receive explicit review records.
    """
    pair=sample_bounds(lo,hi)
    if not pair:return []
    a,b=pair
    target=[(a,b)] if not spans else [(max(a,x),min(b,y)) for x,y in clean_spans(spans) if x<b and a<y]
    return [dict(start=x/RATE,end=y/RATE,reason=reason,parent_start=lo,parent_end=hi)
            for x,y in subtract(target,intervals(accepted,cues=cues) if occupied_samples is None else occupied_samples,MIN_REVIEW)]

def _summary(items):
    return dict(count=len(items),samples=sample_count(items),regions_samples=[list(r) for r in items[:LIMIT]],truncated=len(items)>LIMIT)

class Convergence:
    def __init__(self,spans,rows):
        self.spans=clean_spans(spans)
        self.initial=subtract(self.spans,intervals(rows),1)
        self.previous=self.initial
        self.stages=[]
    def observe(self,name,rows,*,cues=False):
        now=subtract(self.spans,intervals(rows,cues=cues),1)
        progress=subtract(self.previous,now,1)
        regression=subtract(now,self.previous,1)
        record=dict(stage=name,before_samples=sample_count(self.previous),after_samples=sample_count(now),
                    newly_covered_samples=sample_count(progress),newly_uncovered_samples=sample_count(regression),
                    residual_count=len(now))
        record['net_covered_samples']=record['newly_covered_samples']-record['newly_uncovered_samples']
        self.stages.append(record);self.previous=now
    def finish(self,report):
        return dict(schema=2,scope='VAD coverage geometry, not verified transcript correctness',
                    initial=_summary(self.initial),final=_summary(self.previous),stages=list(self.stages),
                    **residual_plan(self.previous,report))


# Reason partition and scheduling are separate. An evidence edge must never
# turn a long residual into several apparently insignificant short gaps.
def residual_plan(gaps, report):
    from .recovery_region_state import summarize_residual
    gaps=union(gaps)
    if not gaps:return dict(action_samples={},intervals=[],interval_count=0,intervals_truncated=False)
    observations={}
    for key, default in (('unresolved','unclassified'),
                         ('independent_pending_windows','independent_budget'),
                         ('independent_review_windows','independent_review')):
        records=report.get(key)
        if not isinstance(records,(tuple,list)):continue
        for r in records:
            if not isinstance(r,dict):continue
            pair=sample_bounds(r.get('start'),r.get('end'))
            if pair:
                reason=str(r.get('reason',default)) if key=='unresolved' else default
                observations.setdefault(reason,[]).append(pair)
    partition=summarize_residual(gaps,observations)
    counts=Counter(); output=[]; i=0
    for r in partition['intervals']:
        a,b=r['start_ms'],r['end_ms']; reasons=set(r['reasons'])
        while i<len(gaps) and gaps[i][1]<=a:i+=1
        parent=gaps[i]
        # Explicit evidence outranks the short-region heuristic. A checkpoint
        # action is a recommendation only, not permission to decode a fragment.
        if reasons&{'vad_pcm_zero_conflict','candidate_pcm_zero','independent_pcm_zero','independent_candidate_pcm_zero','ctc_pcm_zero'}:action='inspect_source'
        elif reasons&{'independent_only_no_verified_timecode','independent_ctc_unconfirmed','ctc_occupied_review','context_boundary_conflict'}:action='review_alignment'
        elif 'independent_budget' in reasons:action='continue_checkpoint'
        elif reasons&{'independent_empty_no_gain','independent_content_conflict','candidate_pcm_preflight'}:action='review_residual'
        elif 'inference_budget' in reasons:action='continue_checkpoint'
        elif reasons&{'independent_partial_coverage','ctc_partial_coverage','partial_coverage','no_material_gain','short_context_partial_coverage','context_native_partial_coverage','partial_agreement_conflict'}:action='review_residual'
        elif 'independent_review' in reasons:action='review_original_audio'
        elif parent[1]-parent[0]<MIN_REVIEW:action='observe_boundary'
        else:action='review_original_audio'
        counts[action]+=b-a
        if len(output)<LIMIT:
            output.append(dict(start_sample=a,end_sample=b,reasons=r['reasons'],action=action,
                               parent_start_sample=parent[0],parent_end_sample=parent[1]))
    return dict(action_samples=dict(counts),intervals=output,interval_count=len(partition['intervals']),
                intervals_truncated=len(partition['intervals'])>LIMIT)


def pending_windows(items):
    """Coalesce exact windows, retaining whether content needs confirmation."""
    groups,_=merge_pending(items)
    return [dict(start=lo,end=hi,confirmation=bool(views))
            for lo,hi,views,_ in groups if sample_bounds(lo,hi)]


def reconcile_independent(report, rows, *, cues=False):
    """Retire covered discovery; preserve covered content as review, not retry.

    The budget count must reflect outstanding work after the latest geometry.
    Never treat a covered confirmation as proof that its words were verified.
    """
    index=OccupiedIndex(intervals(rows,cues=cues))
    pending=[]; review=list(report.get('independent_review_windows',[]))
    covered=0
    for item in report.get('independent_pending_windows',[]):
        if not isinstance(item,dict) or not sample_bounds(item.get('start'),item.get('end')):continue
        if covered_window(index,item['start'],item['end']):
            if item.get('confirmation'):
                review.append(item)
            else:covered+=1
        else:pending.append(item)
    report['independent_pending_windows']=pending
    report['independent_budget_remaining']=len(pending)
    report['independent_review_windows']=review
    report['independent_covered_retired']=report.get('independent_covered_retired',0)+covered
