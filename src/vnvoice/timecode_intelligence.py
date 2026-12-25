"""Bounded, conservative two-sided timing evidence. No speech classifier claim."""
from dataclasses import replace
import wave
import numpy as np


def digital_tail_end(pcm, lo, hi, start_ms):
    """Return a conservative end for an exact-zero suffix, not lexical alignment."""
    if pcm is None or len(pcm) != (hi-lo)*16 or hi-lo < 180:
        return hi
    nz = np.flatnonzero(pcm)
    if nz.size and np.max(np.abs(pcm.astype(np.int32))) >= 160:
        end = lo + int(nz[-1]//16) + 1 + 40
        if hi-end >= 80 and end-start_ms >= 100:
            return end
    return hi


def trim_digital_tails(cues, wav, *, cancel=None):
    """Trim exact digital silence only; retain a 40ms margin and protect overlaps."""
    out = list(cues)
    with wave.open(str(wav), 'rb') as f:
        if (f.getnchannels(), f.getsampwidth(), f.getframerate()) != (1,2,16000):
            return out
        duration = f.getnframes()//16
        order = sorted(range(len(out)), key=lambda i:(out[i].start_ms,out[i].end_ms,i))
        previous_end = 0
        for k,i in enumerate(order):
            if cancel is not None and cancel.is_set(): raise InterruptedError('Đã hủy căn chỉnh')
            c=out[i]
            next_start=out[order[k+1]].start_ms if k+1<len(order) else duration
            overlap=previous_end>c.start_ms or next_start<c.end_ms
            previous_end=max(previous_end,c.end_ms)
            if overlap or c.karaoke or not c.text.strip() or not 0<=c.start_ms<c.end_ms<=duration:
                continue
            lo=max(c.start_ms,c.end_ms-1560); hi=c.end_ms
            if hi-lo<180: continue
            f.setpos(lo*16)
            pcm=np.frombuffer(f.readframes((hi-lo)*16),dtype='<i2')
            end=digital_tail_end(pcm,lo,hi,c.start_ms)
            if end!=hi: out[i]=replace(c,end_ms=end)
    return out


def ctc_boundary_margins(report):
    """Bounded context for flagged edges; never infer lexical timing from PCM."""
    margins={}
    for key,axis,limit in [('unresolved_onsets',0,1500),('unresolved_tails',1,1200)]:
        for region in report.get(key, ()):
            delta=region['end_ms']-region['start_ms']
            if 500<delta<=limit:
                pair=margins.setdefault(region['row'],[500,500])
                pair[axis]=max(pair[axis],min(limit,delta+80))
    return {i:tuple(pair) for i,pair in margins.items()}


def select_ctc_regions(before, after, speech_spans=(), *, per_minute=4, margins=None, boundary_report=None, timing_review=(), selection_report=None):
    """Prioritize changed boundaries or disagreement with nearby VAD edges.
    VAD spans use 16k samples; selection is a heuristic, not a confidence score.
    """
    from bisect import bisect_left
    starts=sorted(a/16 for a,b in speech_spans)
    ends=sorted(b/16 for a,b in speech_spans)
    def distance(x, edges):
        i=bisect_left(edges,x)
        return min((abs(x-e) for e in edges[max(0,i-1):i+1]),default=0)
    # Nearby unrelated VAD boundaries can hide a real unresolved edge in
    # nearest-distance ranking. Carry explicit PCM/VAD disagreement forward.
    unresolved = {}
    for key in ('unresolved_onsets', 'unresolved_tails'):
        for region in (boundary_report or {}).get(key, ()):
            row = region['row']
            delta = region['end_ms'] - region['start_ms']
            if 40 <= delta <= 1500:
                unresolved[row] = max(unresolved.get(row, 0), 80, delta)
    review=set(timing_review)
    ranked=[]
    for i,(a,b) in enumerate(zip(before,after)):
        if b.karaoke or not b.text.strip(): continue
        delta=max(abs(a.start_ms-b.start_ms),abs(a.end_ms-b.end_ms))
        ds=[distance(b.start_ms,starts),distance(b.end_ms,ends)]
        score=max(delta,*(d if 120<=d<=500 else 0 for d in ds),max((margins or {}).get(i,(0,0))),unresolved.get(i,0), 350 if i in review else 0)
        if score>=80: ranked.append((-score,i))
    selected=set(); counts={}
    for _,i in sorted(ranked):
        bucket=after[i].start_ms//60000
        if counts.get(bucket,0)>=per_minute: continue
        selected.add(i); counts[bucket]=counts.get(bucket,0)+1
    if selection_report is not None:
        selection_report.update(ranked=[i for _,i in sorted(ranked)], rate_deferred=sorted({i for _,i in ranked}-selected))
    return selected,len(ranked)-len(selected)
