import random
from vnvoice.speech_workspace import SpeechIntervalIndex, speech_summary, uncovered_ms


def test_index_normalizes_and_half_open():
    index=SpeechIntervalIndex([(20,30),(0,10),(5,12)])
    assert index.visible(12,20)==()
    assert index.visible(11,21)==((0,12),(20,30))
    assert index.at(12) is None
    assert index.at(20)==(20,30)
    assert index.at(30) is None


def test_index_matches_linear_reference():
    rng=random.Random(244)
    spans=[(i*30,i*30+rng.randrange(1,30)) for i in range(10000)]
    index=SpeechIntervalIndex(spans)
    for _ in range(500):
        a=rng.randrange(300000); b=a+rng.randrange(1,1000)
        assert index.visible(a,b)==tuple((x,y) for x,y in spans if x<b and y>a)
        assert index.at(a)==next(((x,y) for x,y in spans if x<=a<y),None)


def test_summary_is_duration_not_count():
    spans=[(0,1000),(1000,2000),(3000,5000)]
    gaps=uncovered_ms(spans,[(0,500,1500,'abc','')])
    assert speech_summary(spans,gaps)==(4000,3000)


def test_gap_precedes_covered_speech():
    base=SpeechIntervalIndex([(0,1000)])
    gap=SpeechIntervalIndex([(400,600)])
    assert (gap.at(500) or base.at(500))==(400,600)
    assert (gap.at(600) or base.at(600))==(0,1000)
