import ast
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock
import pytest
from vnvoice.timeline_math import edit_interval, group_drag_delta

@pytest.mark.parametrize('mode',['move','left','right'])
def test_click_does_not_snap(mode):
    assert edit_interval(123,456,0,mode,1000,100)==(123,456)

def test_group_click_does_not_snap():
    assert group_drag_delta([(123,456),(500,600)],123,0,1000,100)==0

@pytest.fixture
def canvas():
    tree=ast.parse((Path(__file__).parents[1]/'src/vnvoice/pro_timeline.py').read_text())
    cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='TimelineCanvas')
    names={'cancel_drag','set_locked','mouseMoveEvent','_update_drag_at','mouseReleaseEvent'}
    scope=dict(Qt=NS(LeftButton=1),edit_interval=edit_interval,group_drag_delta=group_drag_delta)
    exec(compile(ast.Module(body=[n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name in names],type_ignores=[]),'timeline','exec'),scope)
    obj=NS(drag=(1,123,456,123,'move',(123,456)),group_drag=None,locked=False,SUBTITLE_TRACK_INDEX=2,hidden_tracks=set(),duration=1000,snap=True,time=lambda x:x,preview_timer=Mock(),unsetCursor=Mock(),drag_finished=Mock(),update=Mock(),edit=Mock(),seek=Mock(),group_edit=Mock())
    for name in names: setattr(obj,name,scope[name].__get__(obj))
    return obj

def event(x): return NS(button=lambda:1,position=lambda:NS(x=lambda:x))

def test_release_uses_final_position(canvas):
    canvas.mouseReleaseEvent(event(290))
    canvas.edit.emit.assert_called_once_with(1,300,633)
    canvas.drag_finished.emit.assert_called_once()
    assert canvas.drag is None

def test_release_click_no_edit(canvas):
    canvas.mouseReleaseEvent(event(123))
    canvas.edit.emit.assert_not_called()

def test_lock_cancels_both_drag_modes(canvas):
    canvas.group_drag=({1,2},[(123,456),(500,600)],123,100,123)
    canvas.set_locked(True)
    assert canvas.drag is canvas.group_drag is None
    canvas.mouseReleaseEvent(event(500))
    canvas.edit.emit.assert_not_called(); canvas.group_edit.emit.assert_not_called()
    canvas.drag_finished.emit.assert_called_once()

def test_hidden_track_cancels_release(canvas):
    canvas.hidden_tracks.add(2)
    canvas.mouseReleaseEvent(event(300))
    canvas.edit.emit.assert_not_called(); canvas.drag_finished.emit.assert_called_once()

def test_group_final_release(canvas):
    canvas.drag=None
    canvas.group_drag=({1,2},[(123,456),(500,600)],123,0,123)
    canvas.mouseReleaseEvent(event(290))
    canvas.group_edit.emit.assert_called_once_with((1,2),177)
