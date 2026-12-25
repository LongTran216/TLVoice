from pathlib import Path
import pytest
from vnvoice.overlay_geometry import snap_caption_origin

@pytest.mark.parametrize('size',[810,1080,3413.33])
def test_center_and_safe_edges(size):
    center=(size-100)/2
    assert snap_caption_origin(center+4,0,size,0,100)==center
    assert snap_caption_origin(size*.06+4,0,size,0,100)==pytest.approx(size*.06)
    right=size*.94-100
    assert snap_caption_origin(right-4,0,size,0,100)==pytest.approx(right)

def test_no_snap_far_and_oversize():
    assert snap_caption_origin(200,0,1000,0,100)==200
    assert snap_caption_origin(0,0,100,0,200)==-50
    assert snap_caption_origin(-100,0,1000,0,100)==0

def test_transformed_offset_and_tolerance():
    assert snap_caption_origin(465,0,1000,-10,100,tolerance=6)==460
    assert snap_caption_origin(465,0,1000,-10,100,tolerance=3)==465

def test_invalid():
    with pytest.raises(ValueError): snap_caption_origin(1,0,100,0,10,tolerance=-1)

def test_guides_preview_only_and_drag_opt_in():
    source=((Path(__file__).parents[1]/'src/vnvoice/main.py').read_text() + (Path(__file__).parents[1]/'src/vnvoice/main_widgets.py').read_text())
    assert 'def drawForeground(self, painter, rect)' in source
    assert 'self.snap_enabled = False' in source
    assert "if getattr(self, 'dragging', False) and self.snap_enabled:" in source
    assert 'self.video_position_margin.valueChanged.connect(update_position_guides)' in source
