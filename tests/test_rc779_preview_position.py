import pytest
from vnvoice.frame_preview_geometry import project_caption_position, stored_caption_position, caption_guide

@pytest.mark.parametrize('x,y',[(0,0),(1920,1080),(960,970),(500,500)])
def test_portrait_caption_safe(x,y):
    a,b=project_caption_position(x,y,(720,1280),'Hello',{'font_size':48})
    l,t,w,h=caption_guide()
    assert l<=a<=l+w and t<=b<=t+h

@pytest.mark.parametrize('nx,ny',[(0,0),(.5,.5),(1,1),(.25,.75)])
def test_landscape_roundtrip(nx,ny):
    assert project_caption_position(*stored_caption_position(nx,ny),(1280,720))==pytest.approx((nx,ny))

def test_clamp():
    assert stored_caption_position(-1,2)==(0,1080)
