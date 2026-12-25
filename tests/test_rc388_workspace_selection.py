import ast
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock
import pytest
from vnvoice.workspace_core import active_dialogue_row

@pytest.mark.parametrize('current,selected,count,expected', [(2,[],4,-1),(2,[0,1],4,0),(2,[1,2],4,2),(-1,[3,1],4,1),(4,[4,-1],4,-1),(0,[0],0,-1)])
def test_active_row(current,selected,count,expected):
    assert active_dialogue_row(current,iter(selected),count)==expected

@pytest.fixture
def owner():
    tree=ast.parse((Path(__file__).parents[1]/'src/vnvoice/main.py').read_text())
    fn=next(n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name=='_video_context_cue_selected')
    scope={}; exec(compile(ast.Module(body=[fn],type_ignores=[]),'selection','exec'),scope)
    table=Mock(); table.rowCount.return_value=3; table.blockSignals.return_value=False
    obj=NS(video_cues=table,_video_select_cue=Mock())
    obj.choose=scope[fn.name].__get__(obj)
    return obj

def test_one_refresh(owner):
    owner.choose(1)
    owner.video_cues.selectRow.assert_called_once_with(1)
    assert [c.args for c in owner.video_cues.blockSignals.call_args_list]==[(True,),(False,)]
    owner._video_select_cue.assert_called_once_with()

@pytest.mark.parametrize('row',[-1,3,99])
def test_invalid_event(owner,row):
    owner.choose(row)
    owner.video_cues.selectRow.assert_not_called()
    owner._video_select_cue.assert_not_called()

def test_restore_signal_state_on_error(owner):
    owner.video_cues.blockSignals.return_value=True
    owner.video_cues.selectRow.side_effect=RuntimeError('test')
    with pytest.raises(RuntimeError): owner.choose(1)
    assert owner.video_cues.blockSignals.call_args.args==(True,)
    owner._video_select_cue.assert_not_called()
