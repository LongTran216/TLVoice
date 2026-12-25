"""Paired evaluation on independently annotated, exact source offsets."""
from .story_structure import content_type
from .story_dynamic_identity import is_provisional

def evaluate(source, baseline, reviewed, labels):
    if not isinstance(labels, list) or not labels:
        raise ValueError('Gold must contain independently reviewed labels')
    def indexed(rows):
        return {(r.start,r.end):r.speaker for r in rows if r.kind=='dialogue' and content_type(r) in ('dialogue','thought')}
    before,after=indexed(baseline),indexed(reviewed)
    gold={}
    for item in labels:
        a,b,n=item['start'],item['end'],item['speaker']
        if type(a) is not int or type(b) is not int or not 0<=a<b<=len(source) or not isinstance(n,str) or not n.strip() or n=='Chưa xác định':
            raise ValueError('Invalid gold label')
        if (a,b) in gold:raise ValueError('Duplicate gold offsets')
        if 'text' in item and item['text']!=source[a:b]:raise ValueError('Gold text mismatch')
        gold[a,b]=n
    missing=[list(k) for k in gold if k not in before or k not in after]
    matched={k:n for k,n in gold.items() if k in before and k in after}
    def score(rows):
        provisional=sum(is_provisional(rows[k]) for k in matched)
        answered=sum(rows[k]!='Chưa xác định' and not is_provisional(rows[k]) for k in matched)
        correct=sum(rows[k]==n for k,n in matched.items())
        return {'answered':answered,'provisional':provisional,'correct':correct,'precision':correct/answered if answered else None,'accuracy':correct/len(matched) if matched else None}
    fixed=sum(before[k]!=n and after[k]==n for k,n in matched.items())
    regressed=sum(before[k]==n and after[k]!=n for k,n in matched.items())
    changed=sum(before[k]!=after[k] for k in matched)
    return {'gold_total':len(gold),'matched':len(matched),'missing_offsets':missing,'baseline':score(before),'reviewed':score(after),'fixed':fixed,'regressed':regressed,'changed':changed,'net_correct':fixed-regressed,'complete_alignment':not missing}
