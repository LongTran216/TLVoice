import pytest
from vnvoice.frame_preview_geometry import resized_caption_font
@pytest.mark.parametrize('start,dy,h,expected',[(54,0,540,54),(54,10,540,74),(54,-10,540,34),(54,100,540,120),(54,-100,540,16),(54,20,1080,74)])
def test_resize(start,dy,h,expected):
    assert resized_caption_font(start,dy,h)==expected

def test_invalid_height():
    with pytest.raises(ValueError): resized_caption_font(54,1,0)
