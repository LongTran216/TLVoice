"""Read-only, bounded, snapshot-bound evidence for individual cue review.

A VAD map describes detected activity, not silence truth or transcript accuracy.
Partial gap scans must never be used as negative evidence against existing cues.
"""
import math
from bisect import bisect_right
from .interval_geometry import union
from .subtitle_evidence_store import digest

RATE=16000
LIMIT=256
FULL_MODES=frozenset(('speech_first','speech_first_speaker','adaptive','batch','balanced','precise'))
KINDS=frozenset(('cue_no_activity','cue_low_activity','timing_onset','timing_tail',
                 'timing_unresolved_onset','timing_unresolved_tail'))

def cue_key(cues):
    try:
        return digest([(c.start_ms,c.end_ms,c.text,getattr(c,'speaker',''),bool(getattr(c,'karaoke',False))) for c in cues])
    except (TypeError,ValueError,AttributeError):
        return None

def map_profile(coverage):
    """Validate units and duration when supplied; preserve legacy geometry-only maps."""
    spans=coverage.get('speech_spans')
    if spans is None:return 'not_available',(),None,'unknown'
    duration=coverage.get('duration_seconds')
    total=None
    if 'duration_seconds' in coverage:
        if type(duration) not in (int,float) or not 0<duration<=2**53/RATE or not math.isfinite(duration):
            return 'invalid',(),None,'unknown'
        total=round(duration*RATE)
        if total<=0:return 'invalid',(),None,'unknown'
    if (coverage.get('recovered_audio') or ('schema' in coverage and (type(coverage['schema']) is not int or coverage['schema']!=1))
        or ('sample_rate' in coverage and (type(coverage['sample_rate']) is not int or coverage['sample_rate']!=RATE))):
        return 'invalid',(),total,'unknown'
    if not isinstance(spans,(tuple,list)) or len(spans)>200000 or any(
        not isinstance(p,(tuple,list)) or len(p)!=2 or any(type(x) is not int for x in p)
        or not 0<=p[0]<p[1] or (total is not None and p[1]>total) for p in spans):
        return 'invalid',(),total,'unknown'
    mode=coverage.get('mode')
    director=coverage.get('director')
    full=(mode in FULL_MODES or (mode=='manual' and isinstance(director,dict) and director.get('speech_first') is True)) if isinstance(mode,str) else False
    scope='full' if full and total is not None and coverage.get('schema')==1 and coverage.get('sample_rate')==RATE else 'partial_or_unknown'
    normalized=union(spans)
    return ('available' if normalized else 'empty'),normalized,total,scope

def audit_cue_activity(cues, spans, total, scope):
    """Flag cue-level low activity only with independently scoped full-map data."""
    result=dict(scope=scope,checked=0,no_activity=0,low_activity=0,invalid=0,targets=[],targets_truncated=False)
    if scope!='full' or not spans or total is None:return result
    starts=[a for a,_ in spans];ends=[b for _,b in spans];sums=[0]
    for a,b in spans:sums.append(sums[-1]+b-a)
    def integral(t):
        i=bisect_right(ends,t)
        return sums[i]+(max(0,min(t,ends[i])-starts[i]) if i<len(starts) else 0)
    count=0
    for i,c in enumerate(cues):
        text=getattr(c,'text',None)
        if not isinstance(text,str) or not text.strip() or (text.strip()=='Phụ đề mới' and not getattr(c,'speaker','') and not getattr(c,'karaoke',False)):
            continue
        a,b=getattr(c,'start_ms',None),getattr(c,'end_ms',None)
        if type(a) is not int or type(b) is not int or not 0<=a<b or b*16>total+16 or a*16>=total:
            result['invalid']+=1;continue
        lo,hi=a*16,min(b*16,total)
        result['checked']+=1
        if hi-lo<1600:continue
        support=integral(hi)-integral(lo)
        reason=None
        if support==0:result['no_activity']+=1;reason='cue_no_activity'
        elif support*2<hi-lo:result['low_activity']+=1;reason='cue_low_activity'
        if reason:
            count+=1
            if len(result['targets'])<LIMIT:
                result['targets'].append(dict(row=i,start_sample=lo,end_sample=hi,reason=reason,activity_samples=support))
    result['targets_truncated']=count>LIMIT
    return result

def boundary_targets(cues, proposed, evidence, duration):
    """Capture changed and unresolved edge intervals, not accepted edits."""
    seen=set(); count=0; targets=[]
    def add(i,a,b,reason):
        nonlocal count
        if type(i) is not int or not 0<=i<len(cues) or type(a) is not int or type(b) is not int or not 0<=a<b<=duration:
            return
        entry=(i,a,b,reason)
        if entry in seen:return
        seen.add(entry);count+=1
        if len(targets)<LIMIT:targets.append(dict(row=i,start_sample=a*16,end_sample=b*16,reason=reason))
    for i,(c,p) in enumerate(zip(cues,proposed)):
        if c.start_ms!=p.start_ms:add(i,min(c.start_ms,p.start_ms),max(c.start_ms,p.start_ms),'timing_onset')
        if c.end_ms!=p.end_ms:add(i,min(c.end_ms,p.end_ms),max(c.end_ms,p.end_ms),'timing_tail')
    for key,reason in (('unresolved_onsets','timing_unresolved_onset'),('unresolved_tails','timing_unresolved_tail')):
        for v in evidence.get(key,()):
            if isinstance(v,dict):add(v.get('row'),v.get('start_ms'),v.get('end_ms'),reason)
    # The refinement engine itself bounds the unresolved lists; preserve that
    # truncation even if fewer than LIMIT entries survived validation.
    upstream=any(evidence.get(k+'_count',0)>len(evidence.get(k+'s',())) for k in ('unresolved_onset','unresolved_tail'))
    return dict(cue_key=cue_key(cues),targets=targets,target_count=count,targets_truncated=count>LIMIT or upstream)

def current_boundary_targets(cues, audit, total=None):
    """Never use positional targets from an earlier ASR or hybrid cue list."""
    if not audit:return 'absent',[],False
    key=audit.get('cue_key')
    if key is None:return 'legacy',[],False
    if not isinstance(key,str) or key!=cue_key(cues):return 'stale',[],False
    rows=audit.get('targets',())
    if not isinstance(rows,list) or len(rows)>LIMIT:return 'invalid',[],False
    valid=[]
    for r in rows:
        if not isinstance(r,dict):return 'invalid',[],False
        i,a,b,reason=(r.get(k) for k in ('row','start_sample','end_sample','reason'))
        if (type(i) is not int or not 0<=i<len(cues) or type(a) is not int or type(b) is not int
            or not 0<=a<b or (total is not None and b>total+16) or not isinstance(reason,str) or reason not in KINDS or not reason.startswith('timing_')):
            return 'invalid',[],False
        valid.append(dict(row=i,start_sample=a,end_sample=b,reason=reason))
    return 'current',valid,audit.get('targets_truncated') is True
