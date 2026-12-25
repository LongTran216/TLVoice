"""Deterministic review sampling and scoring. Predictions are never gold labels.
Offsets are Python Unicode character offsets; source digest binds every sample.
"""
import hashlib
import random
from collections import Counter

UNKNOWN = 'Chưa xác định'

def sample_review(text, rows, limit=250, seed=454):
    if limit < 0: raise ValueError('negative limit')
    digest=hashlib.sha256(text.encode('utf-8')).hexdigest()
    groups={'unknown':[], 'proposed':[], 'special':[]}
    for r in rows:
        if r.kind!='dialogue': continue
        if not (0<=r.start<r.end<=len(text)) or text[r.start:r.end]!=r.text:
            raise ValueError('source/span mismatch')
        group='special' if r.method.startswith('structure-') else 'unknown' if r.speaker==UNKNOWN else 'proposed'
        groups[group].append({'start':r.start,'end':r.end,'stratum':group,'baseline_speaker':r.speaker,'baseline_method':r.method,'text':r.text,'before':text[max(0,r.start-500):r.start],'after':text[r.end:r.end+500],'gold_speaker':None,'gold_kind':None})
    rng=random.Random(seed)
    for g in groups.values(): rng.shuffle(g)
    samples=[]
    # Balanced review, not an unbiased estimate of corpus accuracy.
    while len(samples)<limit and any(groups.values()):
        for g in groups.values():
            if g and len(samples)<limit: samples.append(g.pop())
    return {'schema':1,'source_sha256':digest,'source_chars':len(text),'sampling':'balanced-strata-not-population-estimate','samples':sorted(samples,key=lambda x:x['start'])}

def score_review(text, rows, review):
    if review.get('schema')!=1 or review.get('source_sha256')!=hashlib.sha256(text.encode('utf-8')).hexdigest():
        raise ValueError('review source mismatch')
    by_span={(r.start,r.end):r for r in rows if r.kind=='dialogue'}
    counts=Counter(); seen=set()
    for item in review['samples']:
        span=(item['start'],item['end'])
        if span in seen or span not in by_span: raise ValueError('duplicate or missing sample span')
        seen.add(span); r=by_span[span]
        if text[r.start:r.end]!=r.text: raise ValueError('source/span mismatch')
        gold=item.get('gold_speaker'); kind=item.get('gold_kind')
        if kind not in ('character','noncharacter','ambiguous',None): raise ValueError('invalid gold kind')
        if kind!='character':
            counts['unscored' if kind is None else kind]+=1; continue
        if not isinstance(gold,str) or not gold.strip() or gold==UNKNOWN: raise ValueError('missing gold speaker')
        counts['gold_character']+=1
        if r.speaker==UNKNOWN: counts['abstained']+=1
        elif r.speaker==gold: counts['correct']+=1
        else: counts['wrong']+=1
    n=counts['gold_character']; proposed=counts['correct']+counts['wrong']
    return {'counts':dict(counts),'precision':counts['correct']/proposed if proposed else None,'coverage':proposed/n if n else None,'recall':counts['correct']/n if n else None,'scope':'labeled review sample only; not corpus estimate'}
