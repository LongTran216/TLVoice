"""High-specificity textual loop detector for ASR *proposals*.

A loop is not evidence of silence or proof that the wording is wrong.
Existing text remains untouched; a suspect hypothesis cannot authorize an
automatic replacement or fill. Tokens preserve Vietnamese accents/digits;
Han characters are split individually so unspaced Chinese loops are detected.
"""
import unicodedata

POLICY = 'rc1086-loop-review-v1'

def units(text):
    if not isinstance(text, str):
        return []
    out, token = [], []
    for ch in unicodedata.normalize('NFC', text).casefold():
        han = unicodedata.name(ch, '').startswith(('CJK UNIFIED IDEOGRAPH','CJK COMPATIBILITY IDEOGRAPH'))
        if han or not (ch.isalnum() or unicodedata.category(ch).startswith('M')):
            if token:
                out.append(''.join(token)); token.clear()
            if han: out.append(ch)
        else:
            token.append(ch)
    if token: out.append(''.join(token))
    return out

def loop_evidence(text):
    """Return exact consecutive cycle evidence, or None. Linear in input size
    at a fixed maximum period of 16 tokens; no regex backtracking or fuzzy edits.
    Five consecutive cycles of a phrase, or seven single tokens, warrant review.
    """
    seq = units(text)
    n = len(seq)
    for period in range(1, min(16, n//5)+1):
        threshold = 7 if period == 1 else 5
        run = 0
        for i in range(period,n):
            run = run+1 if seq[i]==seq[i-period] else 0
            if run >= (threshold-1)*period:
                return {'period':period,'cycles':threshold,'start_unit':i-run-period+1}
    return None

def loop_risk(text):
    return loop_evidence(text) is not None

def adjacent_loop_indices(cues, *, max_gap_ms=250):
    """Detect loops emitted as several adjacent native segments in one batch.
    Do not bridge larger gaps. Return only contributing candidate indices.
    Never run this over existing subtitles as a destructive operation.
    """
    flagged=set()
    group=[]
    def finish(group):
        if len(group)<3:return
        seq=[];owners=[]
        for i,c in group:
            u=units(c.text);seq.extend(u);owners.extend([i]*len(u))
        # Use the same periodic comparison as loop_evidence, operate on
        # lexical units directly so Han/Latin/numeric boundaries survive.
        n=len(seq)
        for period in range(1,min(16,n//5)+1):
            threshold=7 if period==1 else 5
            i=period
            while i<n:
                if seq[i]!=seq[i-period]:
                    i+=1;continue
                start=i-period
                while i<n and seq[i]==seq[i-period]:i+=1
                if i-start>=threshold*period:
                    implicated=set(owners[start:i])
                    if len(implicated)>=3:flagged.update(implicated)
    for i,c in sorted(enumerate(cues),key=lambda item:(item[1].start_ms,item[1].end_ms)):
        if group and not 0<=c.start_ms-group[-1][1].end_ms<=max_gap_ms:
            finish(group);group=[]
        group.append((i,c))
    finish(group)
    return flagged
