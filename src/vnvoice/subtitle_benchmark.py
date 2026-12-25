"""Compare SRT text against a human reference, independently of cue splitting."""
import argparse
import json
from pathlib import Path
from .cue_alignment import normalized
from .video_tools import read_subtitles


def edit_distance(a,b):
    # Myers bit-vector Levenshtein; Python integers support arbitrary width.
    if len(a)>len(b): a,b=b,a
    if not a: return len(b)
    masks={}
    for i,c in enumerate(a): masks[c]=masks.get(c,0)|(1<<i)
    mask=(1<<len(a))-1; high=1<<(len(a)-1)
    vp=mask; vn=0; score=len(a)
    for c in b:
        eq=masks.get(c,0); xv=eq|vn
        xh=(((eq&vp)+vp)^vp)|eq
        hp=vn|~(xh|vp); hn=vp&xh
        score+=bool(hp&high)-bool(hn&high)
        hp=(hp<<1)|1; hn<<=1
        vp=(hn|~(xv|hp))&mask; vn=(hp&xv)&mask
    return score


def coverage(reference,prediction):
    """Union coverage; overlapping cues count only once, not boundary accuracy."""
    def union(cues):
        out=[]
        for a,b in sorted((c.start_ms,c.end_ms) for c in cues):
            if not 0<=a<b: raise ValueError('Timecode không hợp lệ')
            if out and a<=out[-1][1]: out[-1]=(out[-1][0],max(b,out[-1][1]))
            else: out.append((a,b))
        return out
    a,b=union(reference),union(prediction)
    i=j=shared=0
    while i<len(a) and j<len(b):
        shared+=max(0,min(a[i][1],b[j][1])-max(a[i][0],b[j][0]))
        if a[i][1]<=b[j][1]: i+=1
        else: j+=1
    r=sum(y-x for x,y in a); p=sum(y-x for x,y in b)
    return dict(reference_ms=r,prediction_ms=p,overlap_ms=shared,missed_ms=r-shared,extra_ms=p-shared,
                recall=shared/r if r else None,precision=shared/p if p else None)


def boundary_metrics(reference,prediction):
    """Strict subset: unique exact normalized text, with overlapping intervals.

    Report match coverage explicitly. Repeated/merged/missed cues are not paired.
    """
    from collections import defaultdict
    from statistics import median
    def index(cues):
        result=defaultdict(list)
        for cue in cues:
            text=normalized(cue.text)
            if text: result[text].append(cue)
        return result
    a,b=index(reference),index(prediction)
    pairs=[]
    matched_ids=[]
    import hashlib
    for text,rr in a.items():
        pp=b.get(text,[])
        if len(rr)!=1 or len(pp)!=1: continue
        r,p=rr[0],pp[0]
        if min(r.end_ms,p.end_ms)<=max(r.start_ms,p.start_ms): continue
        pairs.append((p.start_ms-r.start_ms,p.end_ms-r.end_ms))
        matched_ids.append(hashlib.sha256(json.dumps([text,r.start_ms,r.end_ms],ensure_ascii=False,separators=(',',':')).encode('utf-8')).hexdigest())
    def stats(values):
        absolute=sorted(abs(v) for v in values)
        if not values: return None
        import math
        return dict(median_absolute_ms=median(absolute),p90_absolute_ms=absolute[math.ceil(.9*len(absolute))-1],p95_absolute_ms=absolute[math.ceil(.95*len(absolute))-1],median_signed_ms=median(values),within_100ms=sum(v<=100 for v in absolute)/len(absolute))
    # Separate diagnostic. Never inflate the established strict sample.
    repeated=[]
    eligible=sum(len(group) for group in a.values() if len(group)>1)
    for text, group in a.items():
        other=b.get(text, ())
        if len(group)<2 or len(group)!=len(other): continue
        left=sorted(group,key=lambda c:c.start_ms)
        right=sorted(other,key=lambda c:c.start_ms)
        if any(x.end_ms>y.start_ms for seq in (left,right) for x,y in zip(seq,seq[1:])): continue
        if any(min(r.end_ms,p.end_ms)<=max(r.start_ms,p.start_ms) for r,p in zip(left,right)): continue
        repeated.extend((p.start_ms-r.start_ms,p.end_ms-r.end_ms) for r,p in zip(left,right))
    repeat_report=dict(reference_cues=eligible, matched=len(repeated),
                       onset=stats([x for x,_ in repeated]),offset=stats([y for _,y in repeated]),
                       max_error_ms=max((max(abs(x),abs(y)) for x,y in repeated),default=None),
                       policy='Equal counts, ordered nonoverlapping occurrences, pairwise temporal intersection')
    return dict(repeated=repeat_report,matched=len(pairs),matched_reference_ids=sorted(matched_ids),reference_cues=len(reference),prediction_cues=len(prediction),reference_match_rate=len(pairs)/len(reference) if reference else None,onset=stats([a for a,b in pairs]),offset=stats([b for a,b in pairs]),scope='Unique exact text with overlapping time only; excludes repeated, split, merged, nonoverlapping and mismatched text. Negative signed error means early.')


def compare(reference,prediction):
    a=''.join(normalized(c.text) for c in reference)
    b=''.join(normalized(c.text) for c in prediction)
    if not a: raise ValueError('Cần phụ đề chuẩn có nội dung')
    edits=edit_distance(a,b)
    return dict(reference_chars=len(a),prediction_chars=len(b),edits=edits,cer=edits/len(a),reference_cues=len(reference),prediction_cues=len(prediction),short_prediction_cues=sum(c.end_ms-c.start_ms<200 for c in prediction),coverage=coverage(reference,prediction),boundaries=boundary_metrics(reference,prediction),scope='Normalized concatenated text CER and interval coverage; plus boundary error on a strict matched subset; not speaker accuracy. Reference must be human verified and correspond to the same media and language.')


def main(argv=None):
    p=argparse.ArgumentParser(description='So sánh CER của các bản phụ đề với phụ đề chuẩn')
    p.add_argument('reference',type=Path); p.add_argument('predictions',type=Path,nargs='+'); args=p.parse_args(argv)
    ref=read_subtitles(args.reference)
    print(json.dumps([dict(file=str(path),**compare(ref,read_subtitles(path))) for path in args.predictions],ensure_ascii=False,indent=2))

if __name__=='__main__': main()
