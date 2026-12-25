"""Bounded acoustic subdivision for local ASR; not word-level alignment."""

def split_long_span(audio, a, b, rate=16000, *, sentence_boundaries=False):
    import numpy as np
    # Avoid cuts in short utterances. Prefer a sustained local energy valley
    # near the target duration, never split solely by character count.
    minimum = int(1.1*rate)
    target = int((2.5 if sentence_boundaries else 3.2)*rate)
    maximum = int((3.2 if sentence_boundaries else 4.8)*rate)
    step = max(1, int(.02*rate))
    result = []
    while b-a > maximum:
        lo, hi = a+minimum, min(a+maximum, b-minimum)
        if hi <= lo: break
        positions = np.arange(lo, hi+1, step)
        # 100 ms valley versus neighboring 400 ms context.
        def rms(p, half):
            x = audio[max(a,p-half):min(b,p+half)]
            return float(np.sqrt(np.mean(x*x))) if len(x) else 0.
        candidates=[]
        for p in positions:
            p=int(p); quiet=rms(p,int(.05*rate))
            left=rms(p-int(.23*rate),int(.15*rate)); right=rms(p+int(.23*rate),int(.15*rate))
            baseline=min(left,right)
            if baseline > .002 and quiet <= .55*baseline:
                candidates.append((quiet/baseline + .18*abs(p-a-target)/target,p))
        if not candidates:
            # No reliable valley: preserve the original rather than cut a word.
            break
        cut=min(candidates)[1]
        result.append((a,cut)); a=cut
    result.append((a,b))
    return result


def normalized_text(text):
    import unicodedata
    return ''.join(c.casefold() for c in text if not unicodedata.category(c).startswith(('P','Z')) and not c.isspace())


def accept_children(parent, children):
    # A local re-decode can change words. Reject obvious truncation or
    # duplication; this is a safety heuristic, not semantic verification.
    from difflib import SequenceMatcher
    if not children or any(not normalized_text(t) for t in children): return False
    p=normalized_text(parent); c=normalized_text(''.join(children))
    return bool(p and .90 <= len(c)/len(p) <= 1.10 and SequenceMatcher(None,p,c,autojunk=False).ratio() >= .90)
