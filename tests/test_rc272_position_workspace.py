import ast
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
import pytest
from vnvoice.overlay_geometry import bounded_origin, safe_caption_position, normalized_position

SOURCE=(Path(__file__).parents[1]/'src/vnvoice/main.py').read_text()

@pytest.mark.parametrize('height',[810,1080,3413.333])
def test_safe_position(height):
    assert safe_caption_position(960,540,600,100,height)==(960,540)
    x,y=safe_caption_position(0,1080,600,100,height)
    assert x-336>=1920*.06
    assert y*height/1080+56<=height*.94
    assert safe_caption_position(x,y,600,100,height)==(x,y)

def test_oversized_center():
    assert safe_caption_position(10,20,3000,2000,1080)==(960,540)
    assert bounded_origin(0,0,100,0,200)==-50

def test_drag_bounds_transformed_rect():
    assert bounded_origin(-100,0,100,-10,40)==10
    assert bounded_origin(100,0,100,-10,40)==70

def test_invalid_geometry():
    with pytest.raises(ValueError): normalized_position(float('nan'),1,1080)
    with pytest.raises(ValueError): safe_caption_position(0,0,10,10,0)

def test_drag_only_current_even_if_batch_selected():
    node=next(n for n in ast.walk(ast.parse(SOURCE)) if isinstance(n,ast.FunctionDef) and n.name=='_video_overlay_moved')
    ns={'__name__':'vnvoice.main','__package__':'vnvoice'}; exec(compile(ast.Module(body=[node],type_ignores=[]),'main.py','exec'),ns)
    self=SimpleNamespace(video_x=Mock(),video_y=Mock(),video_cues=Mock(),video_position_anchor=Mock(),video_widget=Mock(),_video_active_caption_row=2,_video_apply_position=Mock())
    self._video_selected_row=Mock(return_value=2)
    self.video_widget.canvas.sceneRect().height.return_value=1080
    ns['_video_overlay_moved'](self,100,200)
    self._video_apply_position.assert_called_once_with(scope_override='current')
    self.video_x.setValue.assert_called_once_with(100)

def test_preview_uses_persistent_center():
    assert 'self.setPos(x-rect.center().x(), y-rect.center().y())' in SOURCE
    assert 'safe_caption_position(x,y,width,height,scene_height' in SOURCE
