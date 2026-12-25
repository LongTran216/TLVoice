"""Snapshot + decoded PCM/model-bound handoff from empty packed to context.

A completed empty native pack is NOT proof of silence or missing words.
Only exact original targets with deferred real-context work can skip repeating
the packed stage on opt-in automatic resume. Manual/deep/auto-language runs
never consume this handoff. No transcript or model output is saved here.
"""
from .completion_checkpoint import _read,_write
from .recovery_attempt_evidence import windows,stage_windows,candidate_conflicts
from .interval_geometry import OccupiedIndex,subtract
KIND='context_resume_rc1086_loop_v1'
MAX_ENTRIES=4096

def valid_key(v):
    return isinstance(v,str) and len(v)==64 and all(c in '0123456789abcdef' for c in v)

def _entries(root,key,pcm_key):
    if not valid_key(key) or not valid_key(pcm_key):return []
    data=_read(root,KIND,key)
    if not data or type(data.get('schema')) is not int or data['schema']!=1 or data.get('pcm_key')!=pcm_key:return []
    entries=windows(data.get('windows'))
    if entries is None or len(entries)!=len(set(entries)):return []
    return entries

def resume_targets(root,key,pcm_key,requested):
    target=windows(requested)
    if target is None:return []
    known=set(_entries(root,key,pcm_key))
    return [p for p in target if p in known]

def clear(root,key):
    return True if key is None else _write(root,KIND,key,{'reset':True})

def deferred_after_empty(regions,packed,deep,proposals):
    """Admit only exact empty whole-pack targets with full context deferral.
    A partial context, nonempty native hypothesis or PCM conflict is not
    permission to skip the primary stage. No foreign evidence accepted."""
    targets=windows(regions)
    if targets is None or not isinstance(packed,dict) or not isinstance(deep,dict):return []
    if any(type(r.get('attempt_schema')) is not int or r['attempt_schema']!=1 or r.get('warning') for r in (packed,deep)):return []
    if any(r.get(k,0)!=0 for r in (packed,deep) for k in ('decode_errors','budget_denied','unresolved')):return []
    primary=stage_windows(packed.get('primary_attempted'),targets)
    empty=stage_windows(packed.get('primary_empty_windows'),targets)
    deferred=stage_windows(deep.get('context_deferred'),targets)
    observed=stage_windows(deep.get('context_attempted'),targets)
    zeros=stage_windows(packed.get('pcm_zero_windows'),targets)
    deep_zeros=stage_windows(deep.get('pcm_zero_windows'),targets)
    if any(x is None for x in (primary,empty,deferred,observed,zeros,deep_zeros)):return []
    if subtract(empty,primary,1):return []
    cues=[]
    for c in proposals:
        a,b=getattr(c,'start_ms',None),getattr(c,'end_ms',None)
        if type(a) is not int or type(b) is not int or not 0<=a<b:return []
        cues.append((a,b))
    if subtract(cues,targets,1):return []
    conflicts=candidate_conflicts((packed,deep),targets)
    if conflicts is None:return []
    blocked=OccupiedIndex(cues+zeros+deep_zeros+observed+conflicts)
    e=set(empty); d=OccupiedIndex(deferred)
    return [p for p in targets if p in e and not blocked.overlaps(*p)
            and any(a<=p[0]<p[1]<=b for a,b in d.visible(*p))]

def update(root,key,pcm_key,requested,packed,deep,proposals):
    if not valid_key(key) or not valid_key(pcm_key):return False
    targets=windows(requested)
    if targets is None:return False
    # Only successful returning worker calls can update. No cross-key migration.
    old=set(_entries(root,key,pcm_key));new=set(deferred_after_empty(targets,packed,deep,proposals))
    active=set(targets)
    merged=sorted((old-active)|new)
    if len(merged)>MAX_ENTRIES:return False
    return _write(root,KIND,key,dict(schema=1,pcm_key=pcm_key,windows=merged))
