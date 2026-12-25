"""Conservative sentence reconstruction for Speech-First (no additional model).
Never infer missing characters from context. Speaker labels are evidence only.
"""
from bisect import bisect_left
from math import isfinite
from types import SimpleNamespace
from .precision_asr import trusted_segment_words
from .speech_first import check

ENDS = ('。','！','？','!','?','；',';','.')
INTERJECTIONS = set('啊 呀 哦 嗯 喂 哎 唉 哈 嘿 呃 哼 不 好 是 对 行 滚 走'.split())


def normalized(text):
    return ''.join(text.split())


def complete_words(row):
    return trusted_segment_words(row, tolerance=.001)


class SpeakerEvidence:
    def __init__(self, turns):
        self.turns=sorted((t.start_ms/1000,t.end_ms/1000, self._speaker(t)) for t in turns
                          if t.start_ms>=0 and t.end_ms>t.start_ms)
        self.starts=[a for a,b,s in self.turns]
        self.prefix=[]
        for a,b,s in self.turns: self.prefix.append(max(b,self.prefix[-1] if self.prefix else 0))
    @staticmethod
    def _speaker(turn):
        score=getattr(turn,"support_score",None)
        if score is not None and (not isfinite(score) or score<.7): return "Chưa rõ"
        return str(turn.speaker or "Chưa rõ").strip() or "Chưa rõ"
    def label(self,a,b):
        if b<=a: return None
        i=bisect_left(self.prefix,a); j=bisect_left(self.starts,b)
        hits=[(max(a,x),min(b,y),s) for x,y,s in self.turns[i:j] if min(b,y)>max(a,x)]
        labels={s for x,y,s in hits}
        if len(labels)!=1 or not next(iter(labels),None) or next(iter(labels)) in ('Chưa rõ','Chưa xác định'): return None
        # Require a single turn to cover most of the word/interval; no double-counting.
        if max((y-x for x,y,s in hits),default=0)<.8*(b-a): return None
        return next(iter(labels))


def make_row(words, parents):
    first, last = parents[0], parents[-1]
    # Preserve only the external edges of a parent, never its internal split.
    source_start = getattr(first, 'source_start', first.start) if words[0] is first.words[0] else words[0].start
    source_end = getattr(last, 'source_end', last.end) if words[-1] is last.words[-1] else words[-1].end
    return SimpleNamespace(source_start=source_start, source_end=source_end, start=words[0].start,end=words[-1].end,text=''.join(w.word for w in words),words=words,
        avg_logprob=min(getattr(r,'avg_logprob',-2) for r in parents),
        no_speech_prob=max(getattr(r,'no_speech_prob',0) for r in parents),
        compression_ratio=max(getattr(r,'compression_ratio',1) for r in parents))


def reconstruct(rows, turns=(), cancel=None):
    """Split at explicit punctuation or supported speaker changes. Merge tiny fragments
    only with complete word evidence and a single shared speaker. Preserve all text.
    """
    evidence=SpeakerEvidence(turns); result=[]; splits=merges=0
    for row in rows:
        check(cancel); words=complete_words(row)
        if not words:
            result.append(row); continue
        groups=[[]]
        labels=[evidence.label(w.start,w.end) for w in words]
        for i,w in enumerate(words):
            if i:
                prev=words[i-1]
                changed=labels[i-1] is not None and labels[i] is not None and labels[i-1]!=labels[i]
                punct=prev.word.rstrip().endswith(ENDS) and bool(normalized(''.join(x.word for x in groups[-1])))
                if changed or punct: groups.append([])
            groups[-1].append(w)
        if len(groups)>1 and all(normalized(''.join(w.word for w in g)) for g in groups):
            result.extend(make_row(g,[row]) for g in groups); splits+=len(groups)-1
        else: result.append(row)
    out=[]
    for row in result:
        check(cancel)
        if out:
            left=out[-1]; lw=complete_words(left); rw=complete_words(row)
            def fragment(r):
                text=''.join(c for c in r.text if c.isalnum())
                return 0<len(text)<=2 and text not in INTERJECTIONS and not r.text.rstrip().endswith(ENDS)
            if (lw and rw and (fragment(left) or fragment(row)) and not left.text.rstrip().endswith(ENDS)
                and 0<=row.start-left.end<=.35 and 0<=rw[0].start-lw[-1].end<=.35 and row.end-left.start<=6):
                label=evidence.label(left.start,row.end)
                if label is not None and evidence.label(left.start,left.end)==label==evidence.label(row.start,row.end):
                    out[-1]=make_row(lw+rw,[left,row]); merges+=1; continue
        out.append(row)
    return out, {'split_boundaries':splits,'merged_fragments':merges,'input_rows':len(rows),'output_rows':len(out)}


def guard_alignment(before, after, turns):
    """Do not move a known speaker's cue into an uncertain/other speaker region."""
    evidence=SpeakerEvidence(turns); out=[]; rejected=0
    for old,new in zip(before,after):
        label=evidence.label(old.start_ms/1000,old.end_ms/1000)
        if label and evidence.label(new.start_ms/1000,new.end_ms/1000)!=label:
            new=old; rejected+=1
        out.append(new)
    # Reverting a boundary may overlap a neighbour that was independently adjusted.
    if any(a.end_ms>b.start_ms for a,b in zip(out,out[1:])):
        return list(before),len(before)
    return out,rejected
