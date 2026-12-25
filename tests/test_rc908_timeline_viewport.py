import pytest
from vnvoice.composer_timeline import TimelineViewport, visible_indices, seek_target

@pytest.mark.parametrize('anchor',[0,.25,.5,1])
def test_zoom_anchor(anchor):
    v=TimelineViewport(); v.scale(120,4,anchor); start,span=v.window(120)
    assert span==30 and start+anchor*span==pytest.approx(120*anchor)

def test_scroll_clamp_and_reset():
    v=TimelineViewport(); v.scale(100,4); v.scroll(100,100); assert v.window(100)==(75,25)
    v.scroll(100,-100); assert v.window(100)==(0,25)
    v.reset(); assert v.window(100)==(0,100)

def test_reveal_and_cap():
    v=TimelineViewport(); v.scale(100,1000); assert v.zoom==64
    v.reveal(100,99); start,span=v.window(100); assert start<=99<=start+span

def test_visible_boundaries():
    assert list(visible_indices((0,10,20,30),10,20))==[1]
    assert list(visible_indices((0,10,20,30),11,29))==[1,2]
    assert list(visible_indices((0,10,20),25,30))==[]

def test_zoomed_seek():
    v=TimelineViewport(); v.scale(100,4,.5); start,span=v.window(100)
    assert seek_target((0,40,100),start+.5*span)==(1,10000)
