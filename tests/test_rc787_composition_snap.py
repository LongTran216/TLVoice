import pytest
from vnvoice.overlay_geometry import snap_region_origin
from vnvoice.frame_preview_geometry import caption_guide
from vnvoice.editor_history import EditorHistory, Snapshot

@pytest.mark.parametrize('preset',['social','balanced','wide'])
@pytest.mark.parametrize('axis',[0,1])
def test_edges_and_center(preset,axis):
    g=caption_guide(preset); lo=g[axis]; hi=lo+g[axis+2]
    a,b=10+1000*lo,10+1000*hi
    for target in (a-5,b-5-80,(a+b-80)/2-5):
        assert snap_region_origin(target+2,10,1000,5,80,lo,hi,4)==pytest.approx(target)

def test_no_snap_and_bounds():
    assert snap_region_origin(200,0,1000,0,80,.1,.8,5)==200
    assert snap_region_origin(-50,0,1000,0,80,.1,.8,5)==0

def test_oversized_region_center():
    assert snap_region_origin(101,0,1000,0,600,.2,.6,5)==100

def test_font_history_roundtrip():
    h=EditorHistory(); a=Snapshot(('p',),(54,),54); b=Snapshot(('p',),(70,),70)
    assert h.record(a,b); seen=[]
    assert h.replay(b,seen.append); assert seen[-1].payload==54
    assert h.replay(a,seen.append,True); assert seen[-1].payload==70
