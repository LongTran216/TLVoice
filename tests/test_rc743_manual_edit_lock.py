import ast
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock
import pytest
ROOT=Path(__file__).resolve().parents[1]/'src/vnvoice'
TREE=ast.parse((ROOT/'main.py').read_text())
def method(name):
    node=next(n for n in ast.walk(TREE) if isinstance(n,ast.FunctionDef) and n.name==name)
    node.decorator_list=[]
    env={'QAbstractItemView':NS(NoEditTriggers=0)}
    exec(compile(ast.Module(body=[node],type_ignores=[]),'main','exec'),env)
    return env[name]
@pytest.mark.parametrize('name',['_video_apply_text','_video_apply_position'])
def test_locked_commands_do_not_mutate(name):
    obj=NS(pro_timeline=NS(canvas=NS(locked=True)),video_status=Mock(),video_cues=Mock(),_video_selected_row=Mock())
    method(name)(obj)
    obj.video_status.setText.assert_called_once()
    obj._video_selected_row.assert_not_called()
    assert not obj.video_cues.mock_calls
@pytest.mark.parametrize('locked',[True,False])
def test_sync_lock(locked):
    node=next(n for n in ast.walk(TREE) if isinstance(n,ast.FunctionDef) and n.name=='sync_manual_edit_lock')
    obj=NS(video_cues=Mock(),video_caption_edit=Mock(),video_start=Mock(),video_end=Mock())
    buttons=[Mock() for _ in range(3)]
    env={'self':obj,'QAbstractItemView':NS(NoEditTriggers=0),'original_edit_triggers':7,**dict(zip(['save_cue','apply_pos','safe_pos'],buttons))}
    exec(compile(ast.Module(body=[node],type_ignores=[]),'main','exec'),env)
    env[node.name](locked)
    obj.video_cues.setEditTriggers.assert_called_once_with(0 if locked else 7)
    for field in (obj.video_caption_edit,obj.video_start,obj.video_end): field.setReadOnly.assert_called_once_with(locked)
    for button in buttons: button.setEnabled.assert_called_once_with(not locked)

def test_existing_lock_action_shared():
    main=(ROOT/'main.py').read_text(); timeline=(ROOT/'pro_timeline.py').read_text()
    assert 'self.pro_timeline.lock_action.toggled.connect(sync_manual_edit_lock)' in main
    assert 'self.lock_action = lock' in timeline
    assert 'lock.toggled.connect(self.canvas.set_locked)' in timeline
@pytest.mark.parametrize('row',[-1,0])
def test_focus_only_selected_cue(row):
    obj=NS(_video_workspace_tabs=Mock(),video_inspector_toggle=Mock(),_video_context_kind=None,_video_inspector_tabs=Mock(),video_caption_edit=Mock(),_video_selected_row=lambda:row)
    method('_video_focus_inspector')(obj)
    assert obj.video_caption_edit.setFocus.call_count==int(row>=0)
