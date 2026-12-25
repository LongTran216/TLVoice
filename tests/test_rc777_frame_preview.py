import pytest
from vnvoice.frame_preview_geometry import preview_geometry, caption_guide

@pytest.mark.parametrize('fit,anchor',[('cover_start',0),('cover_20',.2),('cover',.5),('cover_end',1)])
def test_crop(fit,anchor):
    crop,dest=preview_geometry((1920,1080),(720,1280),fit)
    assert crop[0]==pytest.approx((1-crop[2])*anchor)
    assert crop[2]==pytest.approx(720/1280/(1920/1080))
    assert dest==(0,0,1,1)

@pytest.mark.parametrize('fit',['contain','blur'])
def test_contain(fit):
    crop,dest=preview_geometry((1920,1080),(720,1280),fit)
    assert crop==(0,0,1,1)
    assert dest[3]==pytest.approx((720/1280)/(1920/1080))
    assert dest[1]==pytest.approx((1-dest[3])/2)

def test_vertical_crop():
    crop,_=preview_geometry((720,1280),(1920,1080),'cover_end')
    assert crop[1]+crop[3]==pytest.approx(1)

def test_guide():
    x,y,w,h=caption_guide(); assert x==pytest.approx(36/608); assert y+h==pytest.approx(842/1080)

def test_invalid():
    with pytest.raises(ValueError): preview_geometry((0,1),(1,1),'cover')
