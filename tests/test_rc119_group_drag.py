import pytest
from vnvoice.timeline_math import group_drag_delta
from vnvoice.group_timing import plan_shift
from vnvoice.dialogue_model import DialogueRecord

@pytest.mark.parametrize('delta,snap,expected',[(80,0,80),(81,100,100),(-999,0,-100),(999,0,400),(0,0,0)])
def test_group_delta(delta,snap,expected):
    assert group_drag_delta([(100,200),(400,600)],100,delta,1000,snap)==expected

def test_invalid_intervals():
    with pytest.raises(ValueError): group_drag_delta([(2,1)],2,10,100)

def test_shared_move_preserves_durations():
    rows=[DialogueRecord('a',100,200,'a',960,970,'Nam'),DialogueRecord('b',400,600,'b',960,970,'Nữ')]
    delta=group_drag_delta([(100,200),(400,600)],100,999,1000)
    after=plan_shift(rows,[0,1],delta,1000)
    assert [(r.start_ms,r.end_ms) for r in after]==[(500,600),(800,1000)]

def test_stationary_collision_is_rejected():
    rows=[DialogueRecord(str(i),a,b,'a',960,970,'Nam') for i,(a,b) in enumerate([(100,200),(400,600),(700,900)])]
    with pytest.raises(ValueError): plan_shift(rows,[0,1],200,1000)
