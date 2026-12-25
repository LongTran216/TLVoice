from types import SimpleNamespace as S
from unittest.mock import Mock
import pytest
from vnvoice.completion_pipeline import CompletionPipeline, save_pipeline, restore_pipeline
from vnvoice.recovery_stop import save_stop, restore_stop
from vnvoice.auto_recovery_ledger import record_empty, restore_empty
from test_rc574_edit_recovery import method

KEY='a'*64
W=[(0,1000)]
class Result(list): recovery_attempt_complete=True

@pytest.mark.parametrize('history',['stop','empty','reopened','none'])
@pytest.mark.parametrize('fresh',[True,False])
def test_pipeline_history_prompt(tmp_path,history,fresh):
    if history=='stop': assert save_stop(tmp_path,KEY,Result(),'empty')
    if history=='empty': assert record_empty(tmp_path,KEY,1000,W,Result())
    if history=='reopened': assert save_pipeline(tmp_path,KEY,CompletionPipeline(['recover']))
    box=Mock();box.Yes=1;box.question.return_value=0 if fresh else 1
    ui=S(_video_recovery_context=lambda:('source','identity','state',[]),_recognition_content=lambda:'dialogue',video_asr_model=S(currentData=lambda:'small'),video_source_lang=S(text=lambda:'vi'),video_asr_resume=S(isChecked=lambda:True),_video_pipeline_context=lambda *a:(W,'scope',KEY),_video_project_duration=lambda:1000,_video_pipeline_step=Mock())
    method('_video_start_completion_pipeline',PROJECT_DIR=tmp_path,QMessageBox=box)(ui)
    box.warning.assert_not_called();ui._video_pipeline_step.assert_called_once()
    assert box.question.call_count==int(history!='none')
    assert restore_stop(tmp_path,KEY)==('empty' if history=='stop' and not fresh else None)
    assert restore_empty(tmp_path,KEY,1000)==(W if history=='empty' and not fresh else [])

def test_dirty_timing_survives_reopened_recovery(tmp_path):
    run=CompletionPipeline(['timing','recover'],True,{'timing':1,'recover':2})
    assert run.resume_pending(W,[])
    assert save_pipeline(tmp_path,KEY,run)
    restored=restore_pipeline(tmp_path,KEY)
    assert restored==run
    restored.mark('recover')
    assert restored.next_stage({'stage':'recover','gaps':W},has_cues=True)=='retiming'

@pytest.mark.parametrize('kind',['stop','empty'])
def test_manual_reset_failure_blocks_dispatch(tmp_path,monkeypatch,kind):
    if kind=='stop':
        # A stop marker alone no longer proves any window was attempted.
        assert record_empty(tmp_path,KEY,1000,W,Result())
        assert save_stop(tmp_path,KEY,Result(),'empty')
        monkeypatch.setattr('vnvoice.recovery_stop.clear_stop',lambda *a:False)
    else:
        assert record_empty(tmp_path,KEY,1000,W,Result())
        monkeypatch.setattr('vnvoice.auto_recovery_ledger.clear_empty',lambda *a:False)
    box=Mock();box.Yes=1;box.question.return_value=1
    ui=S(_video_recovery_context=lambda:('source','identity','state',[]),_recognition_content=lambda:'dialogue',video_asr_model=S(currentData=lambda:'small'),video_asr_resume=S(isChecked=lambda:True),_video_completion_checkpoint_key=lambda *a:KEY,_video_pipeline_context=lambda *a:(W,'scope',KEY),_video_project_duration=lambda:1000,_video_auto_completion=Mock())
    method('_video_start_auto_completion',PROJECT_DIR=tmp_path,QMessageBox=box)(ui)
    box.warning.assert_called_once();ui._video_auto_completion.assert_not_called()
    assert 'quyền ghi' in box.warning.call_args.args[-1]
