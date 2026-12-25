import random
from types import SimpleNamespace as N
from vnvoice.speaker_alignment import remap_pending_rows, transition_overlap_only
from vnvoice.timeline_math import CueViewportIndex

def test_remap_large_and_unsorted_generator():
    shifts=[(i, i%4+1) for i in range(0,12000,3)]
    rows=list(range(1,12000,3))[::-1]
    applied=[N(row=i,parts=[None]*(delta+1)) for i,delta in shifts]
    assert remap_pending_rows(iter(rows),applied)==tuple(i+sum(d for r,d in shifts if r<i) for i in rows)

def test_duplicate_moving_rows():
    cues=[(9,10,20,'a',''),(2,0,2,'b',''),(9,30,40,'c','')]
    assert CueViewportIndex(cues).visible(100,200,[9])==[cues[0],cues[2]]

def old(words,turns,start,end):
    spans=sorted((max(start,t.start_ms),min(end,t.end_ms),t.speaker) for t in turns if t.end_ms>start and t.start_ms<end and t.end_ms>t.start_ms)
    gaps=[(a.end_ms,b.start_ms) for a,b in zip(words,words[1:]) if a.end_ms<b.start_ms]
    found=False
    for i,(a,b,label) in enumerate(spans):
        for x,y,other in spans[i+1:]:
            if x>=b: break
            if label==other: continue
            finish=min(b,y)
            if finish<=x: continue
            found=True
            if finish-x>120 or not any(g<=x<finish<=h for g,h in gaps): return False
    return found

def test_overlap_parity():
    rng=random.Random(350)
    words=[N(start_ms=i,end_ms=i+100) for i in range(0,2000,200)]
    for _ in range(1000):
        turns=[N(start_ms=(a:=rng.randrange(2000)),end_ms=a+rng.randrange(1,300),speaker=rng.choice('ABC')) for _ in range(rng.randrange(20))]
        assert transition_overlap_only(words,turns,0,2000)==old(words,turns,0,2000)
