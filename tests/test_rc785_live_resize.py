import ast
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock
import pytest

path = Path(__file__).parents[1]/'src/vnvoice/main.py'
tree = ast.parse(path.read_text())
names = {'_video_begin_overlay_resize','_video_finish_overlay_resize'}
from vnvoice.editor_history import committed_edit
ns = {"committed_edit": committed_edit}
exec(compile(ast.Module(body=[n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name in names],type_ignores=[]),str(path),'exec'),ns)

def fixture():
    item=object()
    obj=NS(_queue_active=False,queue=[],pro_timeline=NS(canvas=NS(locked=False)),video_font=Mock(),video_source=Mock(),video_cues=Mock(),_video_selected_row=Mock(return_value=1),_video_active_caption_row=1,_video_begin_overlay_drag=Mock(return_value=True),_video_update_style_preview=Mock(),_video_autosave_session=Mock(),video_status=Mock())
    obj.video_font.value.return_value=54; obj.video_source.text.return_value='a.mp4'; obj.video_cues.item.return_value=item; obj.video_cues.rowCount.return_value=3
    return obj, (54,1,'a.mp4',item,3)

def test_commit_once():
    obj,state=fixture()
    assert ns['_video_begin_overlay_resize'](obj)==state
    assert ns['_video_finish_overlay_resize'](obj,state,64)
    obj.video_font.setValue.assert_called_once_with(64)
    obj._video_autosave_session.assert_called_once()

def test_no_change():
    obj,state=fixture(); assert ns['_video_finish_overlay_resize'](obj,state,54)
    obj.video_font.setValue.assert_not_called(); obj._video_autosave_session.assert_not_called()

@pytest.mark.parametrize('change',[lambda o:setattr(o,'_queue_active',True),lambda o:o.queue.append(1),lambda o:setattr(o.pro_timeline.canvas,'locked',True),lambda o:setattr(o.video_font.value,'return_value',55),lambda o:setattr(o.video_source.text,'return_value','b'),lambda o:setattr(o.video_cues.rowCount,'return_value',4),lambda o:setattr(o._video_selected_row,'return_value',2),lambda o:setattr(o,'_video_active_caption_row',2),lambda o:setattr(o.video_cues.item,'return_value',object())])
def test_stale_resize(change):
    obj,state=fixture(); change(obj)
    assert not ns['_video_finish_overlay_resize'](obj,state,64)
    obj.video_font.setValue.assert_not_called(); obj._video_autosave_session.assert_not_called(); obj._video_update_style_preview.assert_called_once()

def test_start_denied():
    obj,_=fixture(); obj._video_begin_overlay_drag.return_value=False
    assert ns['_video_begin_overlay_resize'](obj) is None
