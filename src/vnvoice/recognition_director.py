"""RC141: explicit recognition policy and conservative regional verification.

Confidence is a heuristic, never a guarantee of transcript completeness.
"""
from .adaptive_asr import policy, suspicious


def build_plan(mode, model, beam, recall, gap_recovery=True):
    # Recall is a separate verification preference, not a quality override.
    deep = mode in ('precise', 'speech_first', 'speech_first_speaker')
    speech_first = mode in ('speech_first', 'speech_first_speaker') or (recall and gap_recovery and mode in ('adaptive', 'batch', 'balanced', 'precise', 'manual'))
    opts = policy('precise' if mode in ('speech_first', 'speech_first_speaker') else 'adaptive' if mode == 'batch' else mode, model, beam)
    return dict(mode=mode, speech_first=speech_first, audit=bool(recall and gap_recovery and mode != 'fast'),
                selective=mode in ('adaptive', 'batch', 'balanced'), deep=deep, options=opts)


def strong_row(row):
    """Require actual word evidence, not defaults for absent confidence."""
    import math
    score=getattr(row,'avg_logprob',None)
    words=getattr(row,'words',None) or []
    from .asr_word_evidence import valid_word_evidence
    if not valid_word_evidence(row): return False
    probs=[getattr(w,'probability',None) for w in words]
    from .precision_asr import valid_interval
    from .asr_recovery import _norm
    silence=getattr(row,'no_speech_prob',None)
    if not (isinstance(score,(int,float)) and math.isfinite(score) and -.25<=score<=0
            and isinstance(silence,(int,float)) and 0<=silence<=.10
            and not suspicious(row) and bool(probs)
            and all(isinstance(p,(int,float)) and math.isfinite(p) and .85<=p<=1 for p in probs)):
        return False
    if not valid_interval(row.start,row.end) or row.start<0:
        return False
    if any(not valid_interval(getattr(w,'start',None),getattr(w,'end',None))
           or w.start<row.start or w.end>row.end
           or not isinstance(getattr(w,'word',None),str) for w in words):
        return False
    if any(b.start<a.start or b.end<a.end for a,b in zip(words,words[1:])):
        return False
    text=_norm(row.text)
    return bool(text) and _norm(''.join(w.word for w in words))==text



def digital_silence(reader, lo, hi, *, cancel=None):
    """Only exact zero PCM qualifies; restore position even on error."""
    pos=reader.tell()
    try:
        import math
        if not all(isinstance(t,(int,float)) and not isinstance(t,bool) and math.isfinite(t) for t in (lo,hi)) or not 0<=lo<hi:
            return False
        if reader.getsampwidth()!=2 or reader.getframerate()!=16000 or reader.getnchannels() not in (1,2): return False
        # A clipped read cannot establish silence for the entire requested window.
        if hi>reader.getnframes()/16000: return False
        # Include every sample cell intersecting the requested interval. Rounding
        # to nearest can hide a nonzero sample at a fractional boundary.
        start=math.floor(lo*16000); end=math.ceil(hi*16000)
        if end<=start or end>reader.getnframes(): return False
        reader.setpos(start)
        while start<end:
            if cancel is not None and cancel.is_set():
                raise InterruptedError("Đã hủy quét PCM im lặng")
            count=min(end-start,16000)
            data=reader.readframes(count)
            if len(data)!=count*reader.getnchannels()*2 or data.count(b"\x00")!=len(data): return False
            start+=count
        return True
    finally:
        reader.setpos(pos)
