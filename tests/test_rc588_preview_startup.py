import ast
from pathlib import Path
from unittest.mock import Mock
from types import SimpleNamespace
import pytest

SOURCE = (Path(__file__).parents[1] / 'src/vnvoice/main.py').read_text(encoding='utf-8')
VIEW = next(n for n in ast.parse(SOURCE).body if isinstance(n, ast.ClassDef) and n.name == 'VideoOverlayView')

def shell(*names):
    class Base:
        def eventFilter(self, obj, event): return True
        def resizeEvent(self, event): self.base_resize = event
        def enterEvent(self, event): self.base_enter = event
        def leaveEvent(self, event): self.base_leave = event
        def mouseMoveEvent(self, event): self.base_move = event
        def drawForeground(self, painter, rect): self.base_draw = rect
    body = [n for n in VIEW.body if isinstance(n, ast.Assign) or isinstance(n, ast.FunctionDef) and n.name in names]
    cls = ast.ClassDef(name='View', bases=[ast.Name(id='Base', ctx=ast.Load())], keywords=[], body=body, decorator_list=[])
    scope = {'Base': Base}
    exec(compile(ast.fix_missing_locations(ast.Module(body=[cls], type_ignores=[])), 'preview', 'exec'), scope)
    return scope['View']()

def test_early_event_does_not_touch_uninitialized_fields_or_viewport():
    v = shell('eventFilter')
    v.viewport = Mock(side_effect=AssertionError('recursive viewport lookup'))
    assert v.eventFilter(object(), object()) is True
    v.viewport.assert_not_called()

def test_ready_event_uses_saved_viewport_without_lookup():
    v = shell('eventFilter')
    v._preview_ready = True
    v._preview_viewport = object()
    v._controls = None
    v.viewport = Mock(side_effect=AssertionError('recursive viewport lookup'))
    assert v.eventFilter(object(), object()) is True
    v.viewport.assert_not_called()

def test_early_virtual_events_delegate_without_accessing_scene():
    v = shell('resizeEvent', 'enterEvent', 'leaveEvent', 'mouseMoveEvent', '_show_controls', 'drawForeground')
    e = object()
    v.resizeEvent(e); v.enterEvent(e); v.leaveEvent(e); v.mouseMoveEvent(e); v.drawForeground(None, e)
    assert v.base_resize is v.base_enter is v.base_leave is v.base_move is v.base_draw is e

def test_real_qt_preview_startup(monkeypatch):
    monkeypatch.setenv('QT_QPA_PLATFORM', 'offscreen')
    pytest.importorskip('PySide6')
    from PySide6.QtWidgets import QApplication
    from vnvoice.main import VideoOverlayView
    app = QApplication.instance() or QApplication([])
    for _ in range(3):
        view = VideoOverlayView(); view.resize(640, 360); view.show(); app.processEvents()
        assert view._preview_ready and view._controls is None
        view.close(); view.deleteLater(); app.processEvents()
