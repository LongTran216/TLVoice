from types import SimpleNamespace
from vnvoice.subtitle_completion import CompletionRun
from vnvoice.completion_checkpoint import save_reviewed_batch, restore_run, _write
KEY='b'*64
DONE=SimpleNamespace(recovery_attempt_complete=True)

def test_renew_preserves_confirmed_not_incomplete():
    run=CompletionRun(max_target_ms=1000)
    spans=[(0,1000),(2000,3000),(4000,5000)]
    run.plan(spans,[],5000); run.record_result(DONE)
    run.plan(spans,[],5000); run.record_result([])
    fresh=run.renew()
    assert fresh.batches==0 and fresh.prior_attempted==[(0,1000)]
    assert fresh.plan(spans,[],5000)[0]==((2000,3000),)

def test_multiple_renewals_roundtrip(tmp_path):
    spans=[(i*2000,i*2000+1000) for i in range(5)]
    run=CompletionRun(max_target_ms=1000)
    for i in range(3):
        assert run.plan(spans,[],10000)[0]==(spans[i],)
        run.record_result(DONE)
        if i<2: run=run.renew()
    assert save_reviewed_batch(tmp_path,KEY,run)
    restored=restore_run(tmp_path,KEY,10000).renew()
    assert restored.prior_attempted==spans[:3]
    assert restored.plan(spans,[],10000)[0]==tuple(spans[3:])

def test_legacy_confirmed_migration(tmp_path):
    assert _write(tmp_path,'reviewed_rc886',KEY,dict(batches=2,before=3000,attempted=[[0,1000]]))
    assert restore_run(tmp_path,KEY,3000).renew().prior_attempted==[(0,1000)]

def test_invalid_history_rejected(tmp_path):
    for prior in ([[0,4000]], [[False,1000]], [[0,2000],[1000,3000]]):
        assert _write(tmp_path,'reviewed_rc887',KEY,dict(batches=1,before=3000,attempted=[],prior=prior))
        assert restore_run(tmp_path,KEY,3000) is None

def test_history_not_proof_of_silence():
    run=CompletionRun(); run.plan([(0,1000)],[],1000); run.record_result(DONE)
    assert run.renew().plan([(0,1000)],[],1000)==((),'attempted')

def test_explicit_reset_blocks_legacy_fallback(tmp_path):
    from vnvoice.completion_checkpoint import clear_reviewed_batch
    assert _write(tmp_path,'reviewed_rc886',KEY,dict(batches=2,before=3000,attempted=[[0,1000]]))
    assert clear_reviewed_batch(tmp_path,KEY)
    assert restore_run(tmp_path,KEY,3000) is None


def test_gui_renew_and_explicit_retry(tmp_path):
    from test_rc574_edit_recovery import method
    from unittest.mock import Mock
    run=CompletionRun(max_target_ms=1000)
    spans=[(0,1000),(2000,3000),(4000,5000)]
    for _ in range(2):
        run.plan(spans,[],5000);run.record_result(DONE)
    assert save_reviewed_batch(tmp_path,KEY,run)
    box=Mock(); box.Yes=1; box.question.return_value=1
    ui=SimpleNamespace(_video_recovery_context=lambda:('source','identity','state',[]),_recognition_content=lambda:'dialogue',video_asr_model=SimpleNamespace(currentData=lambda:'small'),video_asr_resume=SimpleNamespace(isChecked=lambda:True),_video_completion_checkpoint_key=lambda *a:KEY,_video_pipeline_context=lambda *a:(spans,'scope',KEY),_video_project_duration=lambda:5000,_video_auto_completion=Mock(),_video_auto_completion_settings=lambda:(),_video_completion_run_scope=lambda *a:())
    start=method('_video_start_auto_completion',PROJECT_DIR=tmp_path,QMessageBox=box)
    start(ui)
    box.warning.assert_not_called();box.question.assert_not_called()
    fresh=ui._video_auto_completion.call_args.args[0]
    assert fresh.plan(spans,[],5000)[0]==(spans[2],)
    fresh.record_result(DONE);assert save_reviewed_batch(tmp_path,KEY,fresh)
    start(ui)
    box.warning.assert_not_called()
    assert restore_run(tmp_path,KEY,5000) is None
    assert ui._video_auto_completion.call_args.args[0].prior_attempted==[]
