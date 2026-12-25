import random
from types import SimpleNamespace
from vnvoice.interval_index import IntervalIndex
from vnvoice.speaker_quality import SpeakerTurnIndex, assess_cues
from vnvoice.video_tools import Cue


def test_interval_random_parity():
    rng = random.Random(355)
    for n in (0, 1, 64, 129, 1000, 4000):
        rows = [(a := rng.randrange(-100, 100000), a+rng.randrange(-20, 2000)) for _ in range(n)]
        if n: rows[0] = (-100, 200000)
        idx = IntervalIndex(rows, lambda r:r)
        for _ in range(100):
            a = rng.randrange(-200, 200000); b = a+rng.randrange(-10, 4000)
            assert idx.hits(a,b) == [i for i,(x,y) in enumerate(rows) if a<b and x<y and x<b and y>a]


def test_half_open_and_duplicate():
    rows = [(0,10),(10,20),(10,20),(5,5),(20,10)]
    idx = IntervalIndex(rows, lambda r:r)
    assert idx.hits(10,11)==[1,2]
    assert idx.hits(9,10)==[0]
    assert idx.hits(20,21)==[]
    assert idx.hits(10,10)==[]


def test_speaker_stable_order_and_dense_overlap():
    turns = [SimpleNamespace(start_ms=0,end_ms=100000,speaker='A')]
    turns += [SimpleNamespace(start_ms=i*10,end_ms=i*10+5,speaker='B') for i in range(1,5000)]
    turns += [SimpleNamespace(start_ms=49000,end_ms=49003,speaker='C')]
    index=SpeakerTurnIndex(turns)
    for a,b in [(49000,49004),(49005,49010),(0,100000),(100000,100001),(0,0)]:
        expected=tuple(t for t in sorted(turns,key=lambda t:t.start_ms) if a<b and t.start_ms<b and t.end_ms>a)
        assert index.intersecting(a,b)==expected
    assert assess_cues([Cue(49000,49004,'a')],index)[0].overlap
