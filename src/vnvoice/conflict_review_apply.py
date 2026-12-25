"""Explicitly reviewed alternatives for pending recovery cues, not accepted subtitles."""
from collections import defaultdict
from dataclasses import replace


def eligible_proposals(cues, proposals):
    by_key = defaultdict(list)
    for i,c in enumerate(cues):
        by_key[(c.start_ms,c.end_ms,c.text)].append(i)
    grouped = defaultdict(set)
    for p in proposals:
        if not isinstance(p,dict) or p.get('requires_review') is not True:
            continue
        a,b,x,y = (p.get(k) for k in ('start_ms','end_ms','expected_text','replacement_text'))
        if type(a) is not int or type(b) is not int or not 0 <= a < b or not isinstance(x,str) or not isinstance(y,str) or not y.strip() or x==y:
            continue
        ids=by_key.get((a,b,x),())
        if len(ids)==1:
            c=cues[ids[0]]
            if not c.karaoke and '\\k' not in x.lower() and '\\k' not in y.lower():
                grouped[ids[0]].add(y)
    return [(i,cues[i].text,next(iter(ys))) for i,ys in sorted(grouped.items()) if len(ys)==1]


def apply_review(cues, proposals, selected):
    eligible=eligible_proposals(cues,proposals)
    selected=list(selected)
    if any(type(i) is not int or not 0<=i<len(eligible) for i in selected) or len(set(selected))!=len(selected):
        raise ValueError('Lựa chọn đề xuất không hợp lệ.')
    changes={eligible[i][0]:eligible[i][2] for i in selected}
    return [replace(c,text=changes[i]) if i in changes else c for i,c in enumerate(cues)]


def resolve_insertions(cues, proposals, selected, alternatives):
    """Resolve explicit alternate choices only within approved pending insertions."""
    selected=list(selected); alternatives=list(alternatives)
    for values in (selected, alternatives):
        if any(type(i) is not int or not 0<=i<len(cues) for i in values) or len(set(values))!=len(values):
            raise ValueError('Lựa chọn câu không hợp lệ.')
    eligible={i:y for i,_,y in eligible_proposals(cues,proposals)}
    if not set(alternatives)<=set(selected) or not set(alternatives)<=eligible.keys():
        raise ValueError('Đề xuất thay thế không hợp lệ hoặc đã lỗi thời.')
    chosen=set(alternatives)
    return [replace(cues[i],text=eligible[i]) if i in chosen else cues[i] for i in selected]
