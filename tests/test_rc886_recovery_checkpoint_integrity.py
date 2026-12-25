from types import SimpleNamespace
from vnvoice.subtitle_completion import CompletionRun
from vnvoice.completion_checkpoint import save_reviewed_batch, restore_run, _write

KEY='a'*64

def test_incomplete_then_confirmed_checkpoint(tmp_path):
    run=CompletionRun(max_target_ms=1000)
    spans=[(0,1000),(2000,3000),(4000,5000)]
    assert run.plan(spans,[],5000)[0]==((0,1000),)
    run.record_result(SimpleNamespace(recovery_attempt_complete=False))
    assert run.plan(spans,[],5000)[0]==((2000,3000),)
    run.record_result(SimpleNamespace(recovery_attempt_complete=True))
    assert save_reviewed_batch(tmp_path,KEY,run)
    restored=restore_run(tmp_path,KEY,5000)
    assert restored.attempted==[(2000,3000)]
    assert restored.batches==2

def test_partial_first_batch_reopens_on_resume(tmp_path):
    run=CompletionRun(max_target_ms=1000)
    spans=[(0,1000),(2000,3000)]
    run.plan(spans,[],3000)
    run.record_result([])
    assert save_reviewed_batch(tmp_path,KEY,run)
    restored=restore_run(tmp_path,KEY,3000)
    assert restored.attempted==[]
    assert restored.plan(spans,[],3000)[0]==tuple(spans)

def test_incomplete_is_not_no_progress():
    run=CompletionRun()
    run.plan([(0,1000)],[],1000)
    run.record_result([])
    assert run.plan([(0,1000)],[],1000)==((),'incomplete')

def test_legacy_checkpoint_not_trusted(tmp_path):
    assert _write(tmp_path,'reviewed',KEY,dict(batches=1,before=1000,attempted=[[0,1000]]))
    assert restore_run(tmp_path,KEY,1000) is None

def test_confirmed_no_repeat(tmp_path):
    run=CompletionRun(max_target_ms=1000)
    spans=[(0,1000),(2000,3000)]
    run.plan(spans,[],3000)
    run.record_result(SimpleNamespace(recovery_attempt_complete=True))
    assert save_reviewed_batch(tmp_path,KEY,run)
    restored=restore_run(tmp_path,KEY,3000)
    assert restored.plan(spans,[],3000)[0]==((2000,3000),)
