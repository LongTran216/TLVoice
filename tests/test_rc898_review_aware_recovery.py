from types import SimpleNamespace as NS
from vnvoice.subtitle_completion import CompletionRun
from vnvoice.completion_checkpoint import save_reviewed_batch,restore_run
from vnvoice.completion_pipeline import CompletionPipeline
from pathlib import Path
DONE=NS(recovery_attempt_complete=True)
SPANS=[(0,1000),(2000,3000),(4000,5000)]

def cue(a,b): return NS(start_ms=a,end_ms=b,text='test')

def test_mixed_review_keeps_unresolved_window_eligible(tmp_path):
    run=CompletionRun(); assert run.plan(SPANS,[],5000)[0]==tuple(SPANS)
    run.record_result(DONE,unresolved=[cue(2100,2900)])
    assert run.confirmed_attempted==[SPANS[0],SPANS[2]]
    assert run.plan(SPANS,[],5000)==((),'incomplete')
    assert save_reviewed_batch(tmp_path,'a'*64,run)
    restored=restore_run(tmp_path,'a'*64,5000).renew()
    assert restored.plan(SPANS,[],5000)[0]==(SPANS[1],)

def test_rejected_proposal_crossing_windows_blocks_both():
    run=CompletionRun();run.plan(SPANS,[],5000)
    run.record_result(DONE,unresolved=[cue(900,2200)])
    assert run.confirmed_attempted==[SPANS[2]]

def test_outside_or_invalid_evidence_blocks_confirmation():
    for c in (cue(5100,5200),cue(500,100),cue(True,200)):
        run=CompletionRun();run.plan(SPANS,[],5000);run.record_result(DONE,unresolved=[c])
        assert run.confirmed_attempted==[] and run.incomplete_batches==1

def test_incomplete_worker_never_confirms_even_if_approved():
    run=CompletionRun();run.plan(SPANS,[],5000);run.record_result([],unresolved=[])
    assert not run.confirmed_attempted

def test_pending_review_does_not_finish_pipeline():
    run=CompletionRun();run.plan(SPANS,[],5000);run.record_result(DONE,unresolved=[cue(2100,2900)])
    assert not CompletionPipeline().finish_recovery('budget',[SPANS[1]],run.confirmed_attempted)

def test_all_approved_preserves_previous_behavior():
    run=CompletionRun();run.plan(SPANS,[],5000);run.record_result(DONE)
    assert run.confirmed_attempted==SPANS

def test_gui_records_only_after_review_and_checks_actual_insertions():
    src=(Path(__file__).resolve().parents[1]/'src/vnvoice/video_recovery_controller.py').read_text()
    body=src.split('    def _video_review_missing_regions(',1)[1].split('    @committed_edit',1)[0]
    assert body.count('completion_run.record_result(')==2
    assert body.index('completion_run.record_result(results)')>body.index('if not results:')
    assert body.index('completion_run.record_result(results,unresolved=unresolved)')>body.index('self._video_apply_missing_regions(approved')
    assert 'not in present' in body and 'not in approved_keys' in body
