"""Contextual verification without deleting or silently replacing existing speech."""
from .asr_recovery import _shift
from .asr_word_evidence import valid_word_evidence, finite_number
from .recognition_agreement import text_key
import unicodedata

INSERTION_POLICY = "rc1062-lexical-insertion-v1"


def grouped_windows(targets, duration, *, limit=12., bridge=1.5, context=.35):
    """Bounded windows with context, preserving every original target."""
    group=[]
    right=0.
    for lo, hi in targets:
        # Nested cues must not shrink the union or cause a false gap.
        if group and (lo-right>bridge or max(right,hi)-group[0][0]>limit):
            yield max(0.,group[0][0]-context),min(duration,right+context),group
            group=[]
        right=max(right,hi) if group else hi
        group.append((lo,hi))
    if group:
        yield max(0.,group[0][0]-context),min(duration,right+context),group


def project(rows, origin, lo, hi):
    """Only fully contained hypotheses; crossing boundaries require isolated retry."""
    result=[]
    for s in rows:
        a,b=origin+s.start,origin+s.end
        if b<=lo or a>=hi: continue
        if a<lo or b>hi: return None
        # Do not silently drop out-of-target or malformed word evidence.
        if not valid_word_evidence(s): return None
        if any(not lo<=origin+w.start<origin+w.end<=hi for w in (getattr(s,'words',None) or [])):
            return None
        words=[_shift(w,start=origin+w.start-lo,end=origin+w.end-lo)
               for w in (getattr(s,'words',None) or [])
               if lo<=origin+w.start<origin+w.end<=hi]
        result.append(_shift(s,start=a-lo,end=b-lo,words=words))
    return result


def _han(ch):
    return unicodedata.name(ch, '').startswith(('CJK UNIFIED IDEOGRAPH', 'CJK COMPATIBILITY IDEOGRAPH'))


def _lexical_tokens(key):
    """Han characters are independent; other words/numbers keep their boundaries and signs."""
    tokens, run = [], []
    for ch in key:
        if ch.isspace() or _han(ch):
            if run:
                tokens.append(''.join(run)); run.clear()
            if _han(ch): tokens.append(ch)
        else:
            run.append(ch)
    if run: tokens.append(''.join(run))
    return tokens


def missing_parts(original, candidate):
    """Conservative lexical insertion: no edits to existing tokens or inserted signs/numbers.

    Numeric or punctuation-bearing additions remain review candidates, not automatic
    CTC insertions. Terminal display punctuation follows the shared lexical policy.
    """
    from difflib import SequenceMatcher
    a, b = _lexical_tokens(text_key(original)), _lexical_tokens(text_key(candidate))
    if not a or len(b) <= len(a): return []
    result = []
    for op, _, __, j, k in SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op == 'equal': continue
        if op != 'insert': return []
        added = b[j:k]
        if not all(token and token[0].isalpha() and all(ch.isalpha() or unicodedata.category(ch).startswith('M') for ch in token) for token in added):
            return []
        result.append(''.join(added) if all(len(t)==1 and _han(t) for t in added) else ' '.join(added))
    return result


def missing_parts_normalized(a, b):
    """Legacy lossy helper for callers comparing normalized strings; never authorize recovery with it."""
    from difflib import SequenceMatcher
    if not a or not b or len(b)<=len(a): return []
    ops=SequenceMatcher(None,a,b,autojunk=False).get_opcodes()
    if any(op not in ('equal','insert') for op,*_ in ops): return []
    return [b[j:k] for op,_,__,j,k in ops if op=='insert']


def internal_speech_gap(row, spans, minimum=.35):
    """Rank possible in-cue omissions, including leading/trailing uncovered speech, using word timing and VAD overlap.
    A pause is not proof of missing text; malformed word evidence is ignored.
    Spans are sorted, merged 16 kHz sample intervals.
    """
    from bisect import bisect_right
    words=getattr(row,'words',None) or []
    if not isinstance(words, (list, tuple)) or not words or not (finite_number(row.start) and finite_number(row.end) and 0 <= row.start < row.end and finite_number(minimum) and minimum > 0):
        return False
    minimum_samples = max(1, round(minimum*16000))
    last=row.start; holes=[]; text=[]
    for w in words:
        a,b,t=getattr(w,'start',None),getattr(w,'end',None),getattr(w,'word',None)
        if not all(finite_number(v) for v in (a,b)) or not isinstance(t,str) or not t.strip() or not row.start<=a<b<=row.end:
            return False
        if last is not None:
            if a<last: return False
            if round(a*16000)-round(last*16000)>=minimum_samples: holes.append((round(last*16000),round(a*16000)))
        last=b; text.append(t)
    if not text_key(row.text) or text_key(''.join(text))!=text_key(row.text): return False
    if round(row.end*16000)-round(last*16000)>=minimum_samples: holes.append((round(last*16000),round(row.end*16000)))
    for a,b in holes:
        i=max(0,bisect_right(spans,(a,float('inf')))-1)
        covered=0
        while i<len(spans) and spans[i][0]<b:
            x,y=spans[i]; covered+=max(0,min(b,y)-max(a,x)); i+=1
        if covered>=max(3200,(b-a)*.5): return True
    return False
