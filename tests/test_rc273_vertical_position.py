import pytest
from vnvoice.caption_motion import vertical_position, VERTICAL_POSITIONS

@pytest.mark.parametrize('height',[810,1080,3413.33])
def test_vertical_order_and_preserve_x(height):
    ys=[]
    for mode in list(VERTICAL_POSITIONS)[:-1]:
        x,y=vertical_position(mode,231,970,100,height)
        assert x==231
        assert 0<=y<=1080
        ys.append(y)
    assert ys==sorted(set(ys))
    assert ys[2]==540
    assert ys[0]*height/1080>=height*.06+56
    assert ys[-1]*height/1080<=height*.94-56

def test_custom_y_and_distinct_x():
    assert vertical_position('vertical_custom',231,500,100)==(231,500)
    assert vertical_position('vertical_custom',1700,500,100)==(1700,500)
    assert vertical_position('vertical_custom',1700,1080,100)[1]<1080

def test_oversized_and_invalid():
    assert vertical_position('vertical_top',123,200,5000)==(123,540)
    with pytest.raises(ValueError): vertical_position('vertical_top',123,200,10,0)
    with pytest.raises(ValueError): vertical_position('invalid',123,200,10)
