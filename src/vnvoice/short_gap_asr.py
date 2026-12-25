"""Bounded native-word context recovery for short uncovered VAD regions.

A speech map is only planning evidence. Contextual output may include already
covered text: project ONLY complete, native word intervals inside the core.
Two different decoding settings must still agree before publication.
"""
from .asr_word_evidence import valid_word_evidence, finite_number
from .asr_recovery import _norm, _shift

RATE=16000
MINIMUM=1920  # 120 ms
MAXIMUM=9600  # 600 ms (exclusive)
PADDING=9600
MAX_WINDOW=48000  # 3 sec


def short_contexts(holes,total):
    """Group neighboring padded cores without changing the individual cores."""
    groups=[]
    for a,b in sorted(holes):
        if not 0<=a<b<=total or not MINIMUM<=b-a<MAXIMUM:continue
        lo,hi=max(0,a-PADDING),min(total,b+PADDING)
        if groups and lo<=groups[-1][1] and hi-groups[-1][0]<=MAX_WINDOW:
            x,y,cores=groups[-1];groups[-1]=(x,max(y,hi),cores+[(a,b)])
        else:groups.append((lo,hi,[(a,b)]))
    return {(a,b):(lo,hi) for lo,hi,cores in groups for a,b in cores}


def project_native_words(rows, left, right):
    """Return local core rows, or None for unusable/ambiguous timing.

    left/right are seconds relative to decoded context. Text comes only from
    contiguous native words. An intersecting word is never clipped or dropped
    to make a partial phrase look complete. No probability or time invented.
    """
    if not (finite_number(left) and finite_number(right) and 0<=left<right):return None
    out=[];prev=0.
    for row in rows:
        a,b=getattr(row,'start',None),getattr(row,'end',None)
        if not (finite_number(a) and finite_number(b) and prev<=a<b):return None
        prev=b
        if b<=left or a>=right:continue
        words=getattr(row,'words',None)
        if not words or not valid_word_evidence(row):return None
        if any(not a<=w.start<w.end<=b for w in words):return None
        selected=[]
        for w in words:
            if w.end<=left or w.start>=right:continue
            if not left<=w.start<w.end<=right or w.probability<.65:return None
            selected.append(w)
        if not selected:continue
        text=''.join(w.word for w in selected)
        if not _norm(text):return None
        # Preserve exact timing relative to core. No end clamping.
        native=[_shift(w,start=w.start-left,end=w.end-left) for w in selected]
        out.append(_shift(row,start=native[0].start,end=native[-1].end,text=text,words=native))
    return out
