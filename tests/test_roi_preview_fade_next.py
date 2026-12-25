from vnvoice.roi_tracking import compact_proposals
from vnvoice.live_mix import preview_fade
import pytest

def test_compact_preserves_gaps_and_extent():
    rows=[(10,10,100,20,0,.5),(12,10,100,20,.5,1),(12,10,100,20,2,3)]
    assert compact_proposals(rows)==[(10,10,102,20,0,1),rows[-1]]

def test_compact_rejects_large_move_and_overlap():
    rows=[(10,10,100,20,0,1),(90,10,100,20,1,2),(90,10,100,20,1.5,3)]
    assert compact_proposals(rows)==rows

@pytest.mark.parametrize('pos,expected',[(0,0),(500,.5),(1000,1),(4000,1),(4500,.5),(5000,0)])
def test_fade(pos,expected):
    assert preview_fade(pos,5000,1,1)==pytest.approx(expected)

def test_fade_clamp():
    assert preview_fade(1000,2000,30,30)==1
    assert preview_fade(0,0,1,1)==1
