"""Conservative overlap gate for recovery hypotheses; no fabricated timings."""
from .asr_recovery import _norm
from .precision_asr import word_bounds
from .asr_word_evidence import valid_word_evidence


def confidence(row):
    words = getattr(row, "words", None)
    if not words or not valid_word_evidence(row):
        return None
    if not all(row.start <= w.start < w.end <= row.end for w in words):
        return None
    return min(w.probability for w in words)

from .video_tools import Cue
import math
from bisect import bisect_left
from heapq import nsmallest
import unicodedata


def content_identity(text):
    """Only canonical Unicode and whitespace normalization; preserve semantics."""
    return " ".join(unicodedata.normalize("NFC", text).split())


class _StrongOverlapIndex:
    """Exact overlap lookup; prefix maxima skip irrelevant earlier intervals."""
    def __init__(self, entries):
        self.entries = sorted(entries)
        self.starts = [l for l, _, _ in self.entries]
        self.max_ends = []
        end = -1
        for _, h, _ in self.entries:
            end = max(end, h)
            self.max_ends.append(end)

    def competes(self, lo, hi, identity):
        i = bisect_left(self.starts, hi) - 1
        while i >= 0 and self.max_ends[i] > lo:
            l, h, k = self.entries[i]
            if h > lo and (l, h) != (lo, hi) and k != identity:
                return True
            i -= 1
        return False


def select_rows(rows, a, b, conflicts=None):
    # Aggregate exact native intervals before selection. Repeated rows are not
    # independent votes: retain only the strongest valid score per text.
    groups = {}
    for row in sorted(rows,key=lambda r:r.start):
        if not isinstance(row.text,str) or not _norm(row.text) or not (math.isfinite(row.start) and math.isfinite(row.end)):
            continue
        score=confidence(row)
        start,end=word_bounds(row) if score is not None else (row.start,row.end)
        if not a/1000<=start<end<=b/1000: start,end=row.start,row.end
        lo,hi=round(start*1000),round(end*1000)
        if not a<=lo<hi<=b: continue
        text=row.text.strip()
        variants=groups.setdefault((lo,hi),{})
        norm=content_identity(text)
        if norm not in variants:
            variants[norm]=(text,score)
        elif score is not None and (variants[norm][1] is None or score>variants[norm][1]):
            variants[norm]=(variants[norm][0],score)
    # A shifted high-confidence alternative is still a competing hypothesis.
    # Do not assume it is independent merely because its bounds differ.
    strong_groups=_StrongOverlapIndex((l,h,k) for (l,h), variants in groups.items()
                   for k,(_,p) in variants.items() if p is not None and p>=.90)
    accepted=[]
    for (lo,hi),variants in sorted(groups.items(), key=lambda item: item[0][0]):
        choices=list(variants.values())
        text,score=choices[0]
        strong=[(t,p) for t,p in choices[1:] if p is not None and p>=.90]
        # An ambiguous high-confidence alternative must not win by order.
        if (score is not None and score<=.65 and len(strong)==1
                and strong[0][1]-score>=.25):
            candidate, candidate_score=strong[0]
            identity=content_identity(candidate)
            if not strong_groups.competes(lo,hi,identity):
                text,score=candidate,candidate_score
        if accepted and accepted[-1].end_ms>lo:
            old=accepted[-1]
            if conflicts is not None:
                for alternative,_ in choices:
                    if content_identity(old.text)!=content_identity(alternative):
                        conflicts.add((old.start_ms,old.end_ms,lo,hi,old.text,alternative))
            continue
        accepted.append(Cue(lo,hi,text))
        if conflicts is not None:
            for alternative,_ in choices:
                if content_identity(text)!=content_identity(alternative):
                    conflicts.add((lo,hi,lo,hi,text,alternative))
    return accepted


def report_conflicts(conflicts):
    return {'count':len(conflicts),'review_required':bool(conflicts),
            'examples':[dict(kept_start_ms=a,kept_end_ms=b,alternative_start_ms=c,alternative_end_ms=d,kept_text=x,alternative_text=y)
                        for a,b,c,d,x,y in nsmallest(50, conflicts)],
            'examples_limit':50}
