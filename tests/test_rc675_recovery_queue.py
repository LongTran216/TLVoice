import pytest
from vnvoice.mixed_review import MixedReview
from vnvoice.mixed_review_store import save_mixed,restore_mixed
from vnvoice.recovery_workspace import recovery_schedule
from vnvoice.video_tools import Cue
from vnvoice.review_workspace import ReviewRow
from test_rc668_mixed_store import key

def test_resume_accumulates_and_empty_batch(tmp_path):
    k=key(); review=MixedReview(k)
    batches=recovery_schedule([(0,126540,'isolated')])
    review.prepare_recovery(batches)
    c=Cue(100,400,'hello'); v=ReviewRow(100,400,'—','hello')
    review.finish_recovery_batch(k,0,[c],[v],True)
    assert save_mixed(tmp_path,review)
    restored=restore_mixed(tmp_path,k,[],130000)
    assert restored.recovery_cursor==1 and restored.recovery_partial==1
    assert restored.recovery_batches==batches
    restored.finish_recovery_batch(k,1,[],[])
    restored.finish_recovery_batch(k,2,[c],[v])
    assert restored.recovery_cursor==3 and len(restored.proposals())==1
    assert '3/3' in restored.recovery_progress()
    assert save_mixed(tmp_path,restored)
    assert restore_mixed(tmp_path,k,[],130000).recovery_cursor==3

def test_reject_stale_or_duplicate_completion():
    k=key(); review=MixedReview(k)
    review.prepare_recovery((((0,1000,'isolated'),),))
    with pytest.raises(ValueError): review.finish_recovery_batch(key('other'),0,[],[])
    review.finish_recovery_batch(k,0,[],[])
    with pytest.raises(ValueError): review.finish_recovery_batch(k,0,[],[])
    with pytest.raises(ValueError): review.prepare_recovery((((1000,2000,'isolated'),),))

def test_inflight_not_persisted(tmp_path):
    k=key(); review=MixedReview(k)
    review.prepare_recovery((((0,1000,'isolated'),),))
    review.recovery_active=0
    assert save_mixed(tmp_path,review)
    restored=restore_mixed(tmp_path,k,[],4000)
    assert restored.recovery_cursor==0 and restored.recovery_active is None

def test_director_advances_all_batches(tmp_path,monkeypatch):
    from test_rc574_edit_recovery import method
    from types import SimpleNamespace as S
    from unittest.mock import Mock
    import vnvoice.speech_workspace as speech
    import vnvoice.subtitle_completion as completion
    import vnvoice.recovery_workspace as recovery
    k=key(); pending=MixedReview(k); pending.automatic=True
    monkeypatch.setattr(speech,'validated_speech_spans',lambda *a:((0,126540),))
    monkeypatch.setattr(completion,'completion_status',lambda *a:{'gaps':[(0,126540)]})
    monkeypatch.setattr(recovery,'recovery_rows',lambda *a:[(0,126540,'isolated')])
    ui=S(_mixed_subtitle_review=pending,_video_recovery_context=lambda:('source','identity','state',[]),_video_mixed_key=lambda *a:k,
        _video_project_duration=lambda:130000,_video_run_missing_regions=Mock(),_video_stage_mixed=Mock(),video_status=Mock(),video_asr_resume=S(isChecked=lambda:True))
    box=Mock()
    step=method('_video_collect_mixed_next',QMessageBox=box,PROJECT_DIR=tmp_path)
    # The shared planner splits at its actual current budget; assert that
    # every primary and retry batch is dispatched exactly once.
    for i in range(100):
        step(ui,pending)
        if ui._video_stage_mixed.called:
            break
        assert ui._video_run_missing_regions.call_count==i+1
        assert ui._video_run_missing_regions.call_args.kwargs['mixed_batch']==(pending,i)
        pending.finish_recovery_batch(k,i,[],[],True)
    else:
        pytest.fail('Recovery did not converge')
    assert pending.recovery_cursor==len(pending.recovery_batches)>0
    assert pending.recovery_retry_start is not None
    ui._video_stage_mixed.assert_called_once_with('timing',[],[],'source','identity','state',[])
    box.warning.assert_not_called()
