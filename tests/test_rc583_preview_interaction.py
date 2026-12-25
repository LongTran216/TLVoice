import ast
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock
import pytest

MAIN = (Path(__file__).parents[1] / 'src/vnvoice/main.py').read_text(encoding='utf-8')
TREE = ast.parse(MAIN)

def method(name, **scope):
    fn = next(n for n in ast.walk(TREE) if isinstance(n, ast.FunctionDef) and n.name == name and (name != 'eventFilter' or 'self._suppress_click_release' in ast.unparse(n)))
    exec(compile(ast.Module(body=[fn], type_ignores=[]), 'preview', 'exec'), scope)
    return scope[name]

@pytest.mark.parametrize('dragging', [True, False])
def test_player_position_does_not_override_drag(dragging):
    slider = Mock(); slider.isSliderDown.return_value = dragging; slider.blockSignals.return_value = True
    obj = NS(video_seek=slider, video_clock=Mock(), _video_project_duration=lambda: 5000, _video_refresh_caption_at=Mock())
    method('_video_update_position')(obj, 1000)
    if dragging:
        slider.setValue.assert_not_called(); slider.blockSignals.assert_not_called()
    else:
        slider.setValue.assert_called_once_with(1000)
        assert [c.args for c in slider.blockSignals.call_args_list] == [(True,), (True,)]
    obj._video_refresh_caption_at.assert_called_once_with(1000)

def test_double_click_release_does_not_restart_play_timer():
    # The fullscreen callback can run a nested event loop; suppression is set before it.
    source = ast.unparse(next(n for n in ast.walk(TREE) if isinstance(n, ast.FunctionDef) and n.name == 'eventFilter' and 'self._suppress_click_release' in ast.unparse(n)))
    assert source.index('self._suppress_click_release = True') < source.index('self.on_fullscreen_toggle()')
    assert "not getattr(self, '_suppress_click_release', False)" in source

def test_transport_keyboard_and_groove_use_user_action_only():
    assert 'self.video_seek.actionTriggered.connect' in MAIN
    assert 'self.video_seek.valueChanged.connect' not in MAIN
    assert 'QApplication.doubleClickInterval()' in MAIN

def test_double_click_and_release_do_not_toggle_playback():
    class Base:
        def eventFilter(self, obj, event): return False
    cls = next(n for n in TREE.body if isinstance(n, ast.ClassDef) and n.name == 'VideoOverlayView')
    fn = next(n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == 'eventFilter')
    shell = ast.ClassDef(name='View', bases=[ast.Name(id='Base', ctx=ast.Load())], keywords=[], body=[fn], decorator_list=[])
    events = NS(MouseButtonPress=1, MouseButtonRelease=2, MouseButtonDblClick=3, MouseMove=4, Enter=5)
    scope = dict(Base=Base, QEvent=events, Qt=NS(LeftButton=1), VideoSubtitleOverlay=type('Subtitle', (), {}))
    exec(compile(ast.fix_missing_locations(ast.Module(body=[shell],type_ignores=[])), 'preview', 'exec'), scope)
    view = scope['View'](); viewport = object(); view.viewport = lambda: viewport; view._preview_viewport = viewport; view._preview_ready = True
    view.itemAt = lambda _: None; view.scene = lambda: None
    view._controls = None; view._click_timer = Mock(); view.on_fullscreen_toggle = Mock()
    def event(t): return NS(type=lambda:t, button=lambda:1, position=lambda:NS(toPoint=lambda:None))
    view.eventFilter(viewport,event(1)); view.eventFilter(viewport,event(2))
    view._click_timer.start.assert_called_once()
    view.eventFilter(viewport,event(3)); view.eventFilter(viewport,event(2))
    view._click_timer.stop.assert_called_once(); view.on_fullscreen_toggle.assert_called_once()
    view._click_timer.start.assert_called_once()
    view.eventFilter(viewport,event(1)); view.eventFilter(viewport,event(2))
    assert view._click_timer.start.call_count == 2
