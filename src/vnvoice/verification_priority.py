"""Dependency-safe regional priority for recall. Never skips a nonzero interval."""
from bisect import bisect_right
from .speech_first import union, RATE


class VerificationPriority:
    def __init__(self, spans):
        self.spans=union(spans)
        self.ends=[b for _,b in self.spans]
        self.prefix=[0]
        for a,b in self.spans: self.prefix.append(self.prefix[-1]+b-a)

    def _covered_before(self, x):
        i=bisect_right(self.ends,x)
        extra=max(0,min(x,self.spans[i][1])-self.spans[i][0]) if i<len(self.spans) else 0
        return self.prefix[i]+extra

    def key(self, interval):
        lo,hi=interval[:2]; a,b=round(lo*RATE),round(hi*RATE)
        covered=max(0,self._covered_before(b)-self._covered_before(a))
        # VAD-supported omissions first. Tie breaks are chronological for deterministic runs.
        return (-int(covered>0),-covered/max(1,b-a),lo,hi)

    def ordered(self, values):
        return sorted(values,key=self.key)
