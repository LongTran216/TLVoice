"""Native neighboring cue anchors for projected gap recovery.

A contradiction between confident time-aligned words makes the context
unreliable for automatic publication. Missing/uncertain/non-comparable
anchors are NOT contradictions. A conflict stays in the review queue.
"""
from .asr_word_evidence import valid_word_evidence,finite_number
from .recognition_agreement import text_agrees
from .adaptive_asr import suspicious

class BoundaryGuard:
    def __init__(self,rows,cancel=None):
        self.words=[]
        for i,r in enumerate(rows):
            if i%256==0 and cancel is not None and cancel.is_set():raise InterruptedError('Đã hủy kiểm chứng')
            if not all(finite_number(getattr(r,k,None)) for k in ('start','end','avg_logprob','no_speech_prob')):continue
            if r.avg_logprob<-.5 or r.no_speech_prob>.25 or suspicious(r) or not valid_word_evidence(r):continue
            for w in getattr(r,'words',None) or ():
                if r.start<=w.start<w.end<=r.end and w.probability>=.85:
                    self.words.append(w)
        self.words.sort(key=lambda w:(w.start,w.end))
        self.starts=[w.start for w in self.words]

    def compare(self,decoded,context_start,context_end,core_start,core_end):
        from bisect import bisect_left,bisect_right
        tolerance=.06
        if decoded is None:return dict(compared=0,matches=0,conflicts=0,blocked=False)
        source=[];given=[]
        for w in self.words[bisect_left(self.starts,context_start-1e-9):bisect_right(self.starts,context_end)]:
            if context_start-1e-9<=w.start<w.end<=context_end+1e-9 and (w.end<=core_start+1e-9 or w.start>=core_end-1e-9):
                source.append(w)
        for r in decoded:
            if not valid_word_evidence(r,context_end-context_start+1e-9) or not all(finite_number(getattr(r,k,None)) for k in ('start','end','avg_logprob','no_speech_prob')):continue
            if r.avg_logprob<-.5 or r.no_speech_prob>.25 or suspicious(r):continue
            for w in getattr(r,'words',None) or ():
                a,b=w.start+context_start,w.end+context_start
                if r.start<=w.start<w.end<=r.end and context_start<=a<b<=context_end+1e-9 and (b<=core_start+1e-9 or a>=core_end-1e-9) and w.probability>=.85:
                    given.append((a,b,w.word))
        # An unusually dense or overlapping token stream is non-comparable.
        if len(source)>128 or len(given)>128:return dict(compared=0,matches=0,conflicts=0,blocked=False)
        def comparable(w,g):
            a,b,_=g
            return (abs(w.start-a)<=tolerance and abs(w.end-b)<=tolerance
                    and min(w.end,b)-max(w.start,a)>=.8*min(w.end-w.start,b-a))
        # Unique bidirectional pairing; segmentation/overlap ambiguity is
        # not a lexical contradiction. Bound comparisons to the padded window.
        pairs=[]
        for i,w in enumerate(source):
            hits=[j for j,g in enumerate(given) if comparable(w,g)]
            if len(hits)!=1:continue
            j=hits[0]
            if sum(comparable(other,given[j]) for other in source)!=1:continue
            pairs.append((w,given[j]))
        matches=sum(text_agrees(w.word,g[2]) for w,g in pairs)
        conflicts=len(pairs)-matches
        return dict(compared=len(pairs),matches=matches,conflicts=conflicts,blocked=len(pairs)>=2 and conflicts>0)
