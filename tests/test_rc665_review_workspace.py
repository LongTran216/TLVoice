from vnvoice.review_workspace import ReviewRow,selection,summary
from vnvoice.video_tools import Cue
from types import SimpleNamespace as S
from unittest.mock import Mock
import pytest


def test_review_selection_preserves_indices_and_warnings():
    rows=[ReviewRow(0,100,'','a'),ReviewRow(100,200,'old','new','Cần nghe'),ReviewRow(200,300,'','c')]
    assert selection(rows,'safe')=={0,2}
    assert selection(rows,'all')=={0,1,2}
    assert selection(rows,'none')==set()
    assert summary(rows,{0,1})==(2,1,1)
    with pytest.raises(ValueError): summary(rows,{3})

@pytest.mark.parametrize('failure',[True,False])
def test_recovery_rolls_back_partial_table_write(failure):
    import ast
    from pathlib import Path
    tree=ast.parse((Path(__file__).parents[1]/'src/vnvoice/video_recovery_controller.py').read_text())
    node=next(n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name=='_video_apply_missing_regions'); node.decorator_list=[]
    box=Mock(); env=dict(__package__='vnvoice',Cue=Cue,QMessageBox=box);exec(compile(ast.Module(body=[node],type_ignores=[]),'<method>','exec'),env)
    cues=[Cue(0,1000,'old')]; approved=[Cue(1100,1300,'new'),Cue(1400,1600,'new2')]; current=list(cues)
    def append(c,**kw):
        current.append(c)
        if failure and len(current)==3: raise RuntimeError('write failed')
    def restore(s): current[:]=s
    ui=S(_video_recovery_current=lambda *a:True,_video_locked_speaker_rows=lambda *a:set(),_video_project_duration=lambda:2000,_editor_snapshot=lambda:list(current),_editor_restore=Mock(side_effect=restore),_video_append_cue=append,video_x=S(value=lambda:960),video_y=S(value=lambda:970),video_cues=S(rowCount=lambda:len(current)),_video_sort_cues=Mock(),_timeline_refresh=Mock(),_video_autosave_session=Mock(),_video_collect_cues=lambda:current,video_status=Mock())
    env['_video_apply_missing_regions'](ui,approved,'source','id','state',cues)
    if failure:
        assert current==cues
        ui._editor_restore.assert_called_once();box.warning.assert_called_once();ui._video_autosave_session.assert_not_called()
    else:
        assert current==cues+approved
        ui._editor_restore.assert_not_called()


def test_review_workspace_gui(monkeypatch):
    monkeypatch.setenv('QT_QPA_PLATFORM','offscreen')
    pytest.importorskip('PySide6')
    from PySide6.QtWidgets import QApplication
    from vnvoice.review_workspace_dialog import SubtitleReviewWorkspace
    app=QApplication.instance() or QApplication([])
    dialog=SubtitleReviewWorkspace(None,'unused.wav',[ReviewRow(0,100,'','a'),ReviewRow(100,200,'b','c','risk')],title='Test',apply_label='Apply')
    assert not dialog.apply.isEnabled()
    dialog.choose('safe');assert dialog.selected()==[0]
    dialog.choose('all');assert dialog.selected()==[0,1]
    dialog.choose('none');assert not dialog.apply.isEnabled()
    dialog.close()
