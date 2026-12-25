"""Exact per-target scheduling evidence from completed balanced stages.

Does not assert speech, text correctness or silence from an empty ASR result.
A partial batch can prove individual *whole original targets* were attempted.
No unchecked sub-target is silently promoted to confirmed.
"""
from .interval_geometry import union, subtract, OccupiedIndex
MAX_WINDOWS=4096

def windows(value):
    if not isinstance(value,(list,tuple)) or len(value)>MAX_WINDOWS:return None
    if any(not isinstance(p,(list,tuple)) or len(p)!=2 or any(type(x) is not int for x in p)
           or not 0<=p[0]<p[1] for p in value):return None
    return [tuple(p) for p in value]

def within(items, parent):
    return not subtract(items,parent,1)

def valid_native_rows(rows,duration):
    from .deep_gap_recovery import cacheable_context_rows
    try:return cacheable_context_rows(rows,duration) and all(0<=r.start<r.end<=duration for r in rows)
    except (TypeError,ValueError,AttributeError,OverflowError):return False

def stage_windows(items, parent):
    """Reject malformed or foreign stage evidence, not just offending rows."""
    result=windows(items)
    return result if result is not None and within(result,parent) else None

def candidate_conflicts(reports,actual):
    rejected=[]
    for r in reports:
        part=stage_windows(r.get('pcm_zero_candidate_windows',[]),actual)
        count=r.get('pcm_zero_candidates_rejected',0)
        invalid=r.get('invalid_candidate_geometry',0)
        if (part is None or type(count) is not int or count<0 or count<len(part)
            or bool(count)!=bool(part) or type(invalid) is not int or invalid!=0
            or r.get('pcm_zero_candidate_windows_truncated',False) is not False):return None
        rejected.extend(part)
        loops=stage_windows(r.get('loop_candidate_windows',[]),actual)
        count=r.get('loop_candidates_deferred',0)
        if (loops is None or type(count) is not int or count<len(loops)
                or bool(count)!=bool(loops) or r.get('loop_candidate_windows_truncated',False) is not False):return None
        rejected.extend(loops)
    return rejected

def balanced_windows(mode,clipped,regions,packed,deep,proposals,*,verifier='none'):
    """Partition dispatched original targets into confirmed and pending.

    Primary attempt + full valid real-context residual coverage are required,
    except exact source PCM-zero targets (no inference needed).
    A malformed observation or foreign proposal invalidates the proof.
    """
    requested=windows(regions); actual=windows(clipped)
    if mode!='balanced' or verifier!='none' or requested is None or actual is None or not requested:return []
    if not isinstance(packed,dict) or not isinstance(deep,dict):return []
    if type(packed.get('attempt_schema')) is not int or packed['attempt_schema']!=1 or type(deep.get('attempt_schema')) is not int or deep['attempt_schema']!=1 or packed.get('warning') or deep.get('warning'):return []
    if any(r.get(k,0)!=0 for r in (packed,deep) for k in ('decode_errors','budget_denied','unresolved')):return []
    primary=stage_windows(packed.get('primary_attempted'),actual)
    zero=stage_windows(packed.get('pcm_zero_windows'),actual)
    context=stage_windows(deep.get('context_attempted'),actual)
    deep_zero=stage_windows(deep.get('pcm_zero_windows'),actual)
    deferred=stage_windows(deep.get('context_deferred'),actual)
    if any(v is None for v in (primary,zero,context,deep_zero,deferred)):return []
    cues=[]
    for c in proposals:
        a,b=getattr(c,'start_ms',None),getattr(c,'end_ms',None)
        if type(a) is not int or type(b) is not int or not 0<=a<b or not isinstance(getattr(c,'text',None),str) or not c.text.strip():return []
        cues.append((a,b))
    if not within(cues,actual):return []
    # Never treat a PCM-zero report as independently valid if it conflicts
    # with accepted proposal geometry. Keep the region for review.
    if subtract(zero,subtract(zero,cues,1),1) or subtract(deep_zero,subtract(deep_zero,cues,1),1):return []
    rejected=candidate_conflicts((packed,deep),actual)
    if rejected is None:return []
    blocked=OccupiedIndex(rejected)
    covered=union(cues+context+deep_zero)
    pindex=OccupiedIndex(primary); zindex=OccupiedIndex(zero)
    dindex=OccupiedIndex(deferred); cindex=OccupiedIndex(covered)
    def full(index,a,b):return any(x<=a and b<=y for x,y in index.visible(a,b))
    actual_set=set(actual)
    return [p for p in requested if p in actual_set and not blocked.overlaps(*p) and
            (full(zindex,*p) or (full(pindex,*p) and full(cindex,*p) and not dindex.overlaps(*p)))]

def validated_attempt_windows(result,requested):
    """Accept only exact whole targets in the current request; old complete
    workers remain compatible when no new per-target proof is present."""
    target=windows(requested)
    if target is None:return []
    if not hasattr(result,'recovery_attempt_windows'):
        return target if getattr(result,'recovery_attempt_complete',False) is True else []
    evidence=windows(result.recovery_attempt_windows)
    if evidence is None or len(evidence)!=len(set(evidence)) or not set(evidence)<=set(target):return []
    known=set(evidence)
    return [p for p in target if p in known]

def reviewed_attempt_windows(result, requested, unresolved):
    """Only retain targets unaffected by unapproved or foreign proposals."""
    target=windows(requested)
    if target is None:return []
    proven=validated_attempt_windows(result,target)
    blocked=[]
    for c in unresolved:
        a,b=getattr(c,'start_ms',None),getattr(c,'end_ms',None)
        if type(a) is not int or type(b) is not int or not 0<=a<b:return []
        blocked.append((a,b))
    # Legacy batch-wide completion cannot localize a foreign proposal.
    # Both endpoints must be anchored. A proposal spanning two targets
    # blocks both, but a dangling edge makes batch-wide proof ambiguous.
    if blocked and not hasattr(result,'recovery_attempt_windows'):
        anchors=OccupiedIndex(target)
        if any(not anchors.overlaps(a,a+1) or not anchors.overlaps(b-1,b) for a,b in blocked):
            return []
    targets=OccupiedIndex(target)
    if any(not targets.overlaps(a,b) for a,b in blocked):return []
    index=OccupiedIndex(blocked)
    return [p for p in proven if not index.overlaps(*p)]
