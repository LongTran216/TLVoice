"""Conservative routing of same-text ASR evidence to timing review.

A matching transcription is not proof of lexical timing. Original row
identity is retained separately from optional ASR search hints.
"""
from .asr_recovery import _norm, _shift, _timing_agreement
from .recognition_agreement import row_text_agrees, text_key, text_agrees
from .asr_word_evidence import valid_word_evidence, finite_number
from .precision_asr import valid_interval, word_bounds


def valid_timing_rows(rows):
    """Reject malformed intervals before interpreting disagreement as timing error."""
    if not rows: return False
    end=0
    for row in rows:
        a,b=getattr(row,'start',None),getattr(row,'end',None)
        if not (finite_number(a) and finite_number(b) and end<=a<b
                and valid_word_evidence(row) and _norm(row.text)):
            return False
        if any(not a<=w.start<w.end<=b for w in (getattr(row,'words',None) or [])):
            return False
        end=b
    return True


def compare_existing(old, hypotheses, origin):
    """Distinguish invalid evidence from genuine text or timing disagreement."""
    if not finite_number(origin) or origin<0 or not valid_timing_rows([old]) or not valid_timing_rows(hypotheses):
        return 'invalid'
    if old.start<origin: return 'invalid'
    if not row_text_agrees(hypotheses,old.text):
        return 'content_conflict'
    relative = _shift(old,start=old.start-origin,end=old.end-origin,
                      words=[_shift(w,start=w.start-origin,end=w.end-origin)
                             for w in (getattr(old,'words',None) or [])])
    if not valid_timing_rows([relative]): return 'invalid'
    return 'agreement' if _timing_agreement([relative],hypotheses) else 'timing_conflict'


def timing_review(old, reason, hypotheses=(), origin=0):
    a,b=word_bounds(old)
    record = dict(start=old.start,end=old.end,original=old.text,
                  cue_start_ms=max(0,round(a*1000)),cue_end_ms=round(b*1000),reason=reason)
    # These are search hints, never replacement timestamps. Only complete,
    # validated, same-text hypotheses can contribute.
    import math
    if compare_existing(old,hypotheses,origin) in ('agreement','timing_conflict'):
        x=word_bounds(hypotheses[0])[0]+origin
        y=word_bounds(hypotheses[-1])[1]+origin
        if 0<=x<y and math.isfinite(y):
            record.update(hint_start_ms=round(x*1000),hint_end_ms=round(y*1000))
    return record


def matching_cues(cues, records):
    """Match only unique exact text + displayed interval; no fuzzy relocation."""
    keys={}
    for i,c in enumerate(cues):
        if c.karaoke or not text_key(c.text): continue
        k=(c.start_ms,c.end_ms,text_key(c.text))
        keys.setdefault(k,[]).append(i)
    matched=set(); unmatched=0
    for r in records:
        key=(r.get('cue_start_ms'),r.get('cue_end_ms'),text_key(r['original']) if isinstance(r.get('original'),str) else '')
        hits=keys.get(key,())
        if len(hits)==1: matched.add(hits[0])
        else: unmatched+=1
    return matched,unmatched


def review_margins(before, after, records, margins):
    """Merge validated, exact-identity hints into bounded CTC search context."""
    result=dict(margins)
    # Build identity index once; ambiguous identities must never move context.
    keys={}
    for i,c in enumerate(before):
        if not c.karaoke and text_key(c.text):
            keys.setdefault((c.start_ms,c.end_ms,text_key(c.text)),[]).append(i)
    for r in records:
        if not isinstance(r.get('original'),str): continue
        hits=keys.get((r.get('cue_start_ms'),r.get('cue_end_ms'),text_key(r['original'])),())
        if len(hits)!=1 or hits[0]>=len(after): continue
        i=hits[0]; c=after[i]
        if c.karaoke or not text_agrees(c.text,before[i].text): continue
        a,b=r.get('hint_start_ms'),r.get('hint_end_ms')
        if type(a) is not int or type(b) is not int or not 0<=a<b: continue
        left,right=result.get(i,(500,500))
        new=(max(left,min(1500,c.start_ms-a+80)),max(right,min(1200,b-c.end_ms+80)))
        if new!=(left,right): result[i]=new
    return result
