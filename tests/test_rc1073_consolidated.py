from types import SimpleNamespace as S
from vnvoice.adaptive_recovery_plan import select_targets
from vnvoice.subtitle_completion import CompletionRun
from vnvoice.completion_pipeline import CompletionPipeline, save_pipeline, restore_pipeline


def test_overlaps_and_malformed_targets():
    assert select_targets([None, (1,), (0,500), [200,700], (700,900)], [], 1000)==((0,700),(700,900))


def test_outside_proposal_does_not_confirm_other_target():
    run=CompletionRun(); run.last_windows=((0,100),(200,400))
    run.record_result(S(recovery_attempt_complete=True), unresolved=[S(start_ms=50,end_ms=150)])
    assert not run.confirmed_attempted and run.incomplete_batches==1


def test_unconfirmed_stop_not_persisted(tmp_path):
    run=CompletionPipeline(); run.finish_recovery('previous_attempt',[(0,100)],[]); run.mark('recover')
    assert run.recovery_pending
    assert save_pipeline(tmp_path,'a'*64,run)
    assert 'recover' not in restore_pipeline(tmp_path,'a'*64).completed
