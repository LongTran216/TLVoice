"""Shared timecode geometry and task-local occupied evidence."""
import random
import pytest
from vnvoice.interval_geometry import OccupiedIndex, subtract, residual_groups, union
from vnvoice.speech_first import subtract_coverage
from vnvoice.speech_workspace import uncovered_ms
from vnvoice.deep_gap_recovery import residual_windows
from vnvoice.recovery_coverage_index import RecoveryCoverageIndex
from vnvoice.dialogue_recovery import free_ranges, point_window
from vnvoice.video_tools import Cue


@pytest.mark.parametrize('minimum',[0,1,3,8])
def test_subtraction_against_sample_oracle(minimum):
    rng=random.Random(1051)
    for _ in range(120):
        target=[(a:=rng.randrange(60), a+rng.randrange(15)) for _ in range(12)]
        cover=[(a:=rng.randrange(60), a+rng.randrange(15)) for _ in range(12)]
        cells=sorted(set(i for a,b in target for i in range(a,b))-set(i for a,b in cover for i in range(a,b)))
        expected=union((i,i+1) for i in cells)
        assert subtract(target,cover,minimum)==[(a,b) for a,b in expected if b-a>=minimum]


def test_index_updates_against_linear_oracle():
    rng=random.Random(10510)
    raw=[(i/16,(i+1)/16) for i in range(0,2000,3)]
    index=OccupiedIndex(raw)
    for _ in range(200):
        a=rng.randrange(2000)/16; b=a+rng.randrange(1,18)/16
        assert index.visible(a,b)==[p for p in union(raw) if p[0]<b and p[1]>a]
        assert index.overlaps(a,b)==any(x<b and y>a for x,y in raw)
        raw.append((a,b)); index.add(a,b)
        assert index.spans==union(raw)


def test_index_touches_and_bridges():
    x=OccupiedIndex([(0,10),(20,30),(40,50)])
    assert not x.overlaps(10,20)
    assert x.visible(30,40)==[]
    x.add(10,40)
    assert x.spans==[(0,50)]
    assert not x.overlaps(50,51)
    x.add(50,55); x.add(15,15)
    assert x.spans==[(0,55)]


def test_group_preserves_original_context():
    assert list(residual_groups([(0,100),(200,300)],[(0,15),(30,250)],10))==[((0,100),[(15,30)]),((200,300),[(250,300)])]


@pytest.mark.parametrize('minimum',[1,100,200])
def test_workspace_and_recovery_agree(minimum):
    cues=[Cue(100,200,'Phụ đề mới'),Cue(300,500,'real'),Cue(400,600,'another'),Cue(900,1100,'Phụ đề mới',speaker='A')]
    spans=[(0,1200),(100,200),(1200,1400)]
    expected=subtract_coverage(spans,[(300,600),(900,1100)],minimum)
    assert list(uncovered_ms(spans,[(i,c.start_ms,c.end_ms,c.text,c.speaker) for i,c in enumerate(cues)],minimum))==expected
    assert residual_windows(spans,cues,minimum)==expected
    assert RecoveryCoverageIndex(cues).residual(spans,minimum)==expected
    assert free_ranges(cues,1400,minimum)==expected


def test_joined_short_evidence_not_lost():
    spans=[(0,120),(120,240)]
    assert uncovered_ms(spans,[],200)==((0,240),)
    assert residual_windows(spans,[],200)==[(0,240)]


def test_negative_targets_do_not_escape_source():
    spans=[(-500,-100),(-50,200),(300,400)]
    assert RecoveryCoverageIndex([]).residual(spans,1)==residual_windows(spans,[],1)==[(0,200),(300,400)]


def test_no_zero_length_candidates():
    assert subtract_coverage([(0,10)],[(0,10)],0)==[]
    assert free_ranges([Cue(0,10,'x')],10,0)==[]


def test_point_does_not_cross_real_cue():
    cues=[Cue(1000,2000,'real'),Cue(2500,3500,'Phụ đề mới')]
    assert point_window(cues,3000,5000)==(2000,5000)
    with pytest.raises(ValueError): point_window(cues,1500,5000)
