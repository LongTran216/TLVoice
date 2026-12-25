"""Bounded, user-selected gap recovery; real-context grouping, not synthetic lyrics.
Budgets count only new decode calls and actual context seconds. Cached work is free.
"""
from dataclasses import dataclass
import math
from heapq import nsmallest

@dataclass(frozen=True)
class RecoveryPolicy:
    calls: int
    seconds: int
    group_gap_ms: int
    deep: bool
    independent: bool
    retry: bool

POLICIES = {
    'fast': RecoveryPolicy(12, 60, 1200, False, False, False),
    'balanced': RecoveryPolicy(12, 60, 1200, True, False, True),
    'deep': RecoveryPolicy(32, 120, 1200, True, True, True),
}


def split_long_targets(targets, limit_ms=25000):
    """Partition oversized targets without dropping any time interval."""
    out=[]
    for a,b in targets:
        n=max(1,(b-a+limit_ms-1)//limit_ms)
        out.extend((a+(b-a)*i//n,a+(b-a)*(i+1)//n) for i in range(n))
    return out


def split_at_quiet_boundaries(targets, stream, cancel=None, limit_ms=25000):
    """Prefer an exact quiet PCM interval near a balanced cut when slack permits.

    Keep the same number of chunks, exact coverage, and hard decoder limit.
    No signal is discarded; otherwise retain the balanced boundary.
    """
    from .speech_first import check
    from .dialogue_recovery import _pcm
    import numpy as np
    out=[]
    for a,b in targets:
        check(cancel)
        pieces=split_long_targets([(a,b)],limit_ms)
        if len(pieces)==1:
            out.extend(pieces);continue
        start=a
        for i,(_,nominal) in enumerate(pieces[:-1]):
            remaining=len(pieces)-i-1
            lower=max(start+100,b-remaining*limit_ms,nominal-500)
            upper=min(start+limit_ms,b-remaining*100,nominal+500)
            cut=nominal
            if lower<upper:
                lo=max(a,lower-40);hi=min(b,upper+40)
                samples=_pcm(stream,lo*16,hi*16)
                # Require 80 ms of exact digital silence, not merely low volume.
                # Prefix count makes each exact-silence query constant-time.
                nonzero=np.empty(len(samples)+1,dtype=np.int32)
                nonzero[0]=0
                np.cumsum(samples != 0,dtype=np.int32,out=nonzero[1:])
                for candidate in sorted(range(lower,upper+1,10),key=lambda v:abs(v-nominal)):
                    check(cancel)
                    x=(candidate-lo)*16
                    if x>=640 and x+640<=len(samples) and nonzero[x+640]==nonzero[x-640]:
                        cut=candidate;break
            # Earlier adjusted cuts may constrain the next balanced cut.
            cut=max(lower,min(upper,cut)) if lower<=upper else nominal
            out.append((start,cut));start=cut
        out.append((start,b))
    return out


def context_groups(targets, end, gap_ms=0):
    """Group nearby targets, retaining their separate projection bounds.
    Context is real PCM, never exceeds 25 seconds, and may contain existing cues.
    """
    group=[]; lo=hi=0
    for a,b in sorted(targets):
        pad=max(0,min(600,(25000-(b-a))//2))
        left,right=max(0,a-pad),min(end,b+pad)
        if group and (not gap_ms or a-group[-1][1]>gap_ms or right-lo>25000):
            yield lo,hi,group
            group=[]
        if not group: lo=left; hi=right
        else: hi=max(hi,right)
        group.append((a,b))
    if group: yield lo,hi,group


def affordable_prefix(group, end, gap_ms, budget, cancel=None):
    """Longest affordable proper prefix, or one target for explicit deferral.

    For chronological disjoint targets, adding a target cannot shorten the
    context or undo a grouping boundary. Binary search preserves the old
    prefix policy while avoiding repeated scans of every smaller prefix.
    """
    from .speech_first import check
    low, high = 0, len(group)-1
    while low < high:
        check(cancel)
        n = (low+high+1)//2
        pieces = list(context_groups(group[:n], end, gap_ms))
        if len(pieces)==1 and budget.can_claim((pieces[0][1]-pieces[0][0])/1000):
            low=n
        else:
            high=n-1
    check(cancel)
    return max(1,low)


@dataclass
class DecodeBudget:
    call_limit: int
    audio_limit: float
    calls: int=0
    seconds: float=0.0

    def can_claim(self, duration):
        if not isinstance(duration,(int,float)) or isinstance(duration,bool) or not math.isfinite(duration) or duration<=0:
            return False
        if self.calls>=self.call_limit or self.seconds+duration>self.audio_limit+1e-9:
            return False
        return True

    def claim(self, duration):
        if not self.can_claim(duration): return False
        self.calls+=1; self.seconds+=duration
        return True


# Total ceilings for explicit dialogue recovery modes. Stage limits remain
# unchanged; independent verification shares the remaining total.
TOTAL_LIMITS = {"fast": (12, 60), "balanced": (18, 90), "deep": (48, 180)}


class RecoveryLedger:
    """Sequential stages only: unused capacity remains available to later stages."""
    def __init__(self, mode):
        self.total = DecodeBudget(*TOTAL_LIMITS[mode])
        self.stages = {}

    def stage(self, calls, seconds):
        return DecodeBudget(min(calls, self.total.call_limit-self.total.calls),
                            max(0., min(seconds, self.total.audio_limit-self.total.seconds)))

    def commit(self, name, budget):
        if name in self.stages: raise ValueError("Recovery stage already recorded")
        if self.total.calls+budget.calls > self.total.call_limit or self.total.seconds+budget.seconds > self.total.audio_limit+1e-9:
            raise ValueError("Recovery budget exceeded")
        self.total.calls += budget.calls
        self.total.seconds += budget.seconds
        self.stages[name] = dict(calls=budget.calls, audio_seconds=budget.seconds)

    def report(self):
        return dict(calls=self.total.calls, audio_seconds=self.total.seconds,
                    call_limit=self.total.call_limit, audio_limit=self.total.audio_limit,
                    stages=dict(self.stages))


def needs_acoustic_ranking(groups, budget):
    """Ranking only determines which work fits a finite budget.
    If all groups fit, keep deterministic chronological planning and avoid
    reading extra PCM samples solely to order independent recognition calls.
    """
    return (len(groups) > budget.call_limit-budget.calls or
            sum((hi-lo)/1000 for lo,hi,_ in groups) > budget.audio_limit-budget.seconds+1e-9)


def rank_evidence_groups(groups, stream, cancel=None, *, music=False):
    """Advisory priority only. Sample at most three target centres per group.
    Never classify speech from energy or discard quiet/tonal targets. All groups
    remain eligible; checkpointed work is removed by the caller before ranking.
    """
    from .dialogue_recovery import _pcm
    from .background_intelligence import profile
    from .speech_first import check
    ranked=[]
    cache=getattr(stream,'_vnvoice_spectral_evidence',None)
    scores={'out_of_band':0,'unknown':1,'stable_spectrum':2,'variable_spectrum':2 if music else 3}
    ceiling=max(scores.values())
    for lo,hi,targets in groups:
        check(cancel)
        candidates=nsmallest(3,targets,key=lambda t:(-(t[1]-t[0]),t[0]))
        priority=None
        for a,b in candidates:
            check(cancel)
            centre=(a+b)//2
            x,y=max(a,centre-500),min(b,centre+500)
            evidence=cache.profile(stream,x*16,y*16,_pcm,profile) if cache is not None else profile(_pcm(stream,x*16,y*16))
            score=scores[evidence['kind']]
            priority=score if priority is None else max(priority,score)
            # The ranking uses only the maximum, so later samples cannot
            # change a group that has already reached the policy ceiling.
            if priority==ceiling: break
        if priority is None: priority=1
        check(cancel)
        covered=sum(b-a for a,b in targets)
        ranked.append(((-priority,-covered,lo),(lo,hi,targets)))
    return [g for _,g in sorted(ranked,key=lambda item:item[0])]


class PaddingEvidence:
    """Bounded, task-local exact PCM edge evidence for one immutable stream."""
    def __init__(self, stream, limit=512):
        from collections import OrderedDict
        self.stream = stream
        self.limit = max(0, limit)
        self.entries = OrderedDict()
        self.hits = self.reads = 0

    def extent(self, x, y, reverse, cancel=None):
        from .speech_first import check
        from .dialogue_recovery import _pcm
        import numpy as np
        check(cancel)
        if x == y:
            return 0
        key = (x, y, reverse)
        if key in self.entries:
            self.hits += 1
            self.entries.move_to_end(key)
            return self.entries[key]
        self.reads += 1
        samples = _pcm(self.stream, x*16, y*16)
        if len(samples) != (y-x)*16:
            return 0  # Never memoize incomplete reads.
        nz = np.flatnonzero(samples[::-1] if reverse else samples)
        value = int(nz[0])//16 if len(nz) else y-x
        check(cancel)
        if self.limit:
            self.entries[key] = value
            if len(self.entries) > self.limit:
                self.entries.popitem(last=False)
        return value


def fit_silent_padding(stream, lo, hi, target, budget, cancel=None, evidence=None):
    """Budget-denied singleton fallback: remove only exact-zero outer padding.

    Retain up to 300 ms of original context on each edge. Never trim target
    samples, nonzero samples, or change an already affordable context.
    """
    from .speech_first import check
    a,b=target
    check(cancel)
    if not lo<=a<b<=hi or budget.can_claim((hi-lo)/1000): return None
    left=max(0,a-lo-300); right=max(0,hi-b-300)
    if not budget.can_claim((hi-lo-left-right)/1000): return None
    if evidence is None or evidence.stream is not stream:
        evidence = PaddingEvidence(stream, limit=0)
    l=evidence.extent(lo,lo+left,False,cancel)
    r=evidence.extent(hi-right,hi,True,cancel)
    if not budget.can_claim((hi-lo-l-r)/1000): return None
    # Keep as much original context as the actual budget allows.
    low,high=1,l+r
    while low<high:
        mid=(low+high)//2
        if budget.can_claim((hi-lo-mid)/1000): high=mid
        else: low=mid+1
    trim_left=min(l,(low+1)//2)
    trim_right=min(r,low-trim_left)
    trim_left=low-trim_right
    check(cancel)
    return lo+trim_left,hi-trim_right
