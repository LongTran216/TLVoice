from vnvoice.adaptive_recovery_plan import select_targets
from vnvoice.video_tools import Cue

def test_multiple_short_boundary_gaps_under_pressure():
    windows=[(0,40000),(41000,81000),(90000,90300),(95000,95400),(99000,99500)]
    cues=[Cue(90300,91000,'a'),Cue(95400,96000,'b'),Cue(99500,100000,'c')]
    result=select_targets(windows,cues,45000)
    assert all(p in result for p in windows[2:])
    assert sum(b-a for a,b in result)<=45000
    assert any(a==0 for a,b in result)

def test_invalid_and_duplicate_windows():
    assert select_targets([(0,500),(0,500),(-100,100),(900,800),(600,650)],[],1000)==((0,500),)

def test_slot_reserved_for_long_gap():
    result=select_targets([(0,40000),(50000,50300),(60000,60400)],[Cue(50300,51000,'a'),Cue(60400,61000,'b')],10000,2)
    assert len(result)==2 and result[0][0]==0
