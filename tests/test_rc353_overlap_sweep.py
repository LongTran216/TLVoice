import random
from types import SimpleNamespace as N
from vnvoice.speaker_alignment import transition_overlap_only
from vnvoice.speaker_quality import assess_cues
from test_rc350_review_geometry import old

def test_dense_overlap_parity():
    rng=random.Random(353)
    for _ in range(1500):
        words=[N(start_ms=i,end_ms=i+100) for i in range(0,2000,200)]
        turns=[N(start_ms=(a:=rng.randrange(2000)),end_ms=a+rng.randrange(1,300),speaker=rng.choice('ABC')) for _ in range(rng.randrange(50))]
        assert transition_overlap_only(words,turns,0,2000)==old(words,turns,0,2000)
        cue=N(start_ms=0,end_ms=2000)
        expected=any(a.speaker!=b.speaker and max(0,a.start_ms,b.start_ms)<min(2000,a.end_ms,b.end_ms) for i,a in enumerate(turns) for b in turns[i+1:])
        assert assess_cues([cue],turns)[0].overlap==expected

def test_dense_same_speaker_then_short_transition():
    words=[N(start_ms=0,end_ms=100),N(start_ms=300,end_ms=400)]
    turns=[N(start_ms=0,end_ms=200,speaker='A') for _ in range(3000)] + [N(start_ms=150,end_ms=400,speaker='B')]
    assert transition_overlap_only(words,turns,0,400)
    assert assess_cues([N(start_ms=0,end_ms=400)],turns)[0].overlap

def test_touching_and_nested():
    turns=[N(start_ms=0,end_ms=100,speaker='A'),N(start_ms=20,end_ms=40,speaker='A'),N(start_ms=100,end_ms=200,speaker='B')]
    assert not assess_cues([N(start_ms=0,end_ms=200)],turns)[0].overlap
    turns[-1].start_ms=99
    assert assess_cues([N(start_ms=0,end_ms=200)],turns)[0].overlap
