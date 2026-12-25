"""Word-timestamp-based subtitle alignment; never guesses timing from text length."""
from dataclasses import dataclass
from math import isfinite
import re, unicodedata

@dataclass(frozen=True)
class AlignedWord:
    text: str
    start_ms: int
    end_ms: int

def from_whisper_words(segments):
    out=[]
    for segment in segments:
        for word in getattr(segment,'words',None) or []:
            try:
                a,b=float(word.start),float(word.end)
            except (TypeError, ValueError):
                continue
            if isfinite(a) and isfinite(b) and 0 <= a < b:
                out.append(AlignedWord(str(word.word).strip(),round(a*1000),round(b*1000)))
    return out

def align_cue_to_words(cue_text, words, earliest_ms=0, latest_ms=None):
    def norm(s):
        return re.sub(r'[^\w]+','',unicodedata.normalize('NFC',s).casefold())
    tokens=[norm(t) for t in str(cue_text).split()]
    tokens=[t for t in tokens if t]
    if not tokens: return None
    pool=[w for w in words if w.start_ms >= earliest_ms and (latest_ms is None or w.end_ms <= latest_ms)]
    matches = set()
    for i in range(len(pool)-len(tokens)+1):
        group = pool[i:i+len(tokens)]
        if [norm(w.text) for w in group] != tokens:
            continue
        if any(not 0 <= w.start_ms < w.end_ms for w in group):
            continue
        if any(not 0 <= b.start_ms-a.end_ms <= 650 for a,b in zip(group,group[1:])):
            continue
        matches.add((group[0].start_ms,group[-1].end_ms))
        if len(matches)>1:
            return None
    return next(iter(matches)) if matches else None
