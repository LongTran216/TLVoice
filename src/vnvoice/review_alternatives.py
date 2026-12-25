"""Volatile hints from one retry, never a source of approved edits."""
from bisect import bisect_left, bisect_right
from .asr_word_evidence import finite_number
from .recognition_agreement import text_agrees, text_key


def alternatives(cues, coverage):
    audit=coverage.get('recall_audit') if isinstance(coverage,dict) else None
    items=audit.get('uncertain_existing') if isinstance(audit,dict) else None
    if not isinstance(items,(list,tuple)):return {}
    order=sorted(range(len(cues)),key=lambda i:cues[i].start_ms)
    starts=[cues[i].start_ms for i in order]
    ends=[cues[i].end_ms for i in order]
    # Prefix maximum handles nested and overlapping captions. Require one
    # unambiguous overlap, never guess which of two speakers owns a retry.
    for i in range(1,len(ends)):ends[i]=max(ends[i-1],ends[i])
    choices={}
    for item in items[:512]:
        if not isinstance(item,dict) or item.get('reason')!='single_retry_unconfirmed':continue
        lo,hi=item.get('start'),item.get('end')
        if not (finite_number(lo) and finite_number(hi) and 0<=lo<hi<=10**8):continue
        a,b=round(lo*1000),round(hi*1000)
        l,r=bisect_right(ends,a),bisect_left(starts,b)
        if r!=l+1:continue
        i=order[l]; cue=cues[i]
        overlap=min(b,cue.end_ms)-max(a,cue.start_ms)
        if b<=a or overlap*4<3*max(b-a,cue.end_ms-cue.start_ms):continue
        candidate=item.get('candidate')
        if (not isinstance(candidate,str) or len(candidate)>300 or not text_key(candidate)
                or any(char in candidate for char in '<>{}\\') or not candidate.isprintable()
                or not text_agrees(cue.text,item.get('original')) or text_agrees(cue.text,candidate)
                or getattr(cue,'karaoke',False) or '\\k' in cue.text.lower()):continue
        choices.setdefault(i,set()).add(candidate.strip())
    return {i:next(iter(v)) for i,v in choices.items() if len(v)==1}


def bind(signature,cues,hints):
    if not signature or not hints:return None
    from .subtitle_acceptance import cue_fingerprints
    keys=cue_fingerprints(cues)
    return signature,{keys[i]:v for i,v in hints.items() if i in keys}


def lookup(record,identity,cues):
    if not isinstance(record,tuple) or len(record)!=2 or record[0]!=identity:return {}
    from .subtitle_acceptance import cue_fingerprints
    hints=record[1]
    return {i:hints[key] for i,key in cue_fingerprints(cues).items() if key in hints}
