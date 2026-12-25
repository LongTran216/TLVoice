"""RC1068: uniquely anchored native-word insertion evidence.

A lexical edit is not acoustic evidence. Require both retry views to locate
each added token inside the same previously uncovered VAD-supported interval,
while preserved tokens still align to the original native word intervals.
No audio or cue is mutated here.
"""
from .completeness_asr import _lexical_tokens, missing_parts
from .recognition_agreement import text_key, joined_text
from .asr_word_evidence import valid_word_evidence
from .speech_first import RATE

POLICY = 'rc1068-native-insertion-anchor-v1'


def _tokens(rows, origin):
    tokens=[];last=-1.
    for row in rows:
        if not getattr(row,'words',None) or not valid_word_evidence(row):return None
        for w in row.words:
            if not row.start<=w.start<w.end<=row.end or w.start<last:return None
            last=w.end
            parts=_lexical_tokens(text_key(w.word))
            for token in parts:tokens.append((token,origin+w.start,origin+w.end,w.probability))
    if not tokens or [t[0] for t in tokens]!=_lexical_tokens(text_key(joined_text(rows))):return None
    return tokens


def _unique_embedding(old,new):
    # Greedy earliest and latest subsequence locate the same positions iff the
    # embedding is unique. Repeated ambiguous words must go to manual review.
    a=[];j=0
    for v in old:
        while j<len(new) and new[j]!=v:j+=1
        if j==len(new):return None
        a.append(j);j+=1
    b=[];j=len(new)-1
    for v in reversed(old):
        while j>=0 and new[j]!=v:j-=1
        if j<0:return None
        b.append(j);j-=1
    return a if a==list(reversed(b)) else None


def _same_location(a,b,tolerance=.18):
    # Require actual overlap of native word intervals; tiny boundary jitter is
    # allowed only if both edges remain close.
    overlap=min(a[2],b[2])-max(a[1],b[1])
    return overlap>0 and abs(a[1]-b[1])<=tolerance and abs(a[2]-b[2])<=tolerance


def _coverage(lo,hi,spans):
    a,b=round(lo*RATE),round(hi*RATE)
    return sum(max(0,min(b,y)-max(a,x)) for x,y in spans)/max(1,b-a)


def verify_insertion(old,first,second,origin,spans):
    # Old coordinates are absolute; retries are relative to their decode window.
    candidate=joined_text(first)
    if not missing_parts(old.text,candidate) or text_key(candidate)!=text_key(joined_text(second)):
        return None,'lexical_conflict'
    a,b,c=_tokens([old],0),_tokens(first,origin),_tokens(second,origin)
    if not a or not b or not c:return None,'native_words_unavailable'
    if [x[0] for x in b]!=[x[0] for x in c]:return None,'native_token_conflict'
    pos=_unique_embedding([x[0] for x in a],[x[0] for x in b])
    if pos is None:return None,'ambiguous_insertion_position'
    if any(not _same_location(a[i],b[j],.28) or not _same_location(a[i],c[j],.28) or not _same_location(b[j],c[j]) for i,j in enumerate(pos)):
        return None,'existing_word_displaced'
    evidence=[]
    for k,(left,right) in enumerate(zip([-1]+pos,pos+[len(b)])):
        if left+1==right:continue
        lo=old.start if k==0 else a[k-1][2]
        hi=old.end if k==len(a) else a[k][1]
        # Adjacent Chinese characters may share the same native word interval.
        # Never manufacture a sub-word timecode inside that interval.
        if hi-lo<.199 or _coverage(lo,hi,spans)<.5:return None,'no_supported_original_hole'
        for j in range(left+1,right):
            x,y=b[j],c[j]
            if min(x[3],y[3])<.55 or not _same_location(x,y) or not (lo-.015<=min(x[1],y[1]) and max(x[2],y[2])<=hi+.015):
                return None,'inserted_word_outside_hole_or_conflict'
            if min(_coverage(x[1],x[2],spans),_coverage(y[1],y[2],spans))<.5:
                return None,'inserted_word_no_vad'
            evidence.append(dict(token=x[0],start=round(max(lo,x[1],y[1]),4),end=round(min(hi,x[2],y[2]),4),
                                 hole_start=lo,hole_end=hi,first=[x[1],x[2]],second=[y[1],y[2]],confidence=min(x[3],y[3])))
    if not evidence or any(e['end']<=e['start'] for e in evidence):return None,'empty_anchor'
    return evidence,'native_anchor_agreement'


def native_preflight(old,first,origin,spans):
    """One-view necessary conditions only; never confirm or authorize insertion.

    A failed condition here cannot be repaired by a second view under the
    two-view RC1068 policy, because both views must individually satisfy it.
    The candidate stays available for manual review, not labeled as rejected
    speech or confirmed silence.
    """
    if not missing_parts(old.text,joined_text(first)):return False,'lexical_conflict'
    a,b=_tokens([old],0),_tokens(first,origin)
    if not a or not b:return False,'native_words_unavailable'
    pos=_unique_embedding([x[0] for x in a],[x[0] for x in b])
    if pos is None:return False,'ambiguous_insertion_position'
    if any(not _same_location(a[i],b[j],.28) for i,j in enumerate(pos)):return False,'existing_word_displaced'
    count=0
    for k,(left,right) in enumerate(zip([-1]+pos,pos+[len(b)])):
        if left+1==right:continue
        lo=old.start if k==0 else a[k-1][2]
        hi=old.end if k==len(a) else a[k][1]
        if hi-lo<.199 or _coverage(lo,hi,spans)<.5:return False,'no_supported_original_hole'
        for j in range(left+1,right):
            x=b[j]
            if x[3]<.55 or not(lo-.015<=x[1]<x[2]<=hi+.015):return False,'inserted_word_outside_hole_or_conflict'
            if _coverage(x[1],x[2],spans)<.5:return False,'inserted_word_no_vad'
            if round(min(hi,x[2]),4)<=round(max(lo,x[1]),4):return False,'empty_anchor'
            count+=1
    return (True,'eligible_second_view') if count else (False,'empty_anchor')
