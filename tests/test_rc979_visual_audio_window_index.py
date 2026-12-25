import random
from vnvoice.visual_speaker_fusion import _AudioWindowIndex, fuse
from test_rc528_av_fusion import fixture


def test_random_overlap_equivalence():
    rng = random.Random(979)
    for _ in range(100):
        rows = []
        for i in range(rng.randrange(100)):
            a = rng.randrange(1000)
            rows.append(dict(row=i,start_ms=a,end_ms=a+rng.randrange(1,300)))
        rng.shuffle(rows)
        index = _AudioWindowIndex(rows)
        for _ in range(100):
            lo = rng.randrange(1200); hi = lo+rng.randrange(1,200)
            matches = [r for r in rows if r['start_ms']<hi and r['end_ms']>lo]
            assert index.unique_overlap(lo,hi) == (matches[0] if len(matches)==1 else None)


def test_nested_and_touching():
    rows = [dict(start_ms=0,end_ms=100),dict(start_ms=20,end_ms=30),dict(start_ms=100,end_ms=120)]
    index = _AudioWindowIndex(rows)
    assert index.unique_overlap(30,100)==rows[0]
    assert index.unique_overlap(20,30) is None
    assert index.unique_overlap(100,120)==rows[2]
    assert index.unique_overlap(120,130) is None


def test_fusion_nested_competitor_and_offscreen():
    a,v=fixture(())
    a['rows'].insert(0,dict(row=2,start_ms=2000,end_ms=3000,label='Other',locked=False))
    assert fuse(a,v)['results'][0]['status']=='no_visible_face_audio_retained'
    a['rows'][0].update(start_ms=100,end_ms=200)
    assert fuse(a,v)['results'][0]['status']=='ambiguous_audio_window'
