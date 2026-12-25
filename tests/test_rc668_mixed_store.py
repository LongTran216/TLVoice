from vnvoice.mixed_review_store import save_mixed, restore_mixed, discard_mixed, storage_key
from vnvoice.mixed_review import MixedReview, timing_views
from vnvoice.review_workspace import ReviewRow
from vnvoice.video_tools import Cue
from vnvoice.cue_alignment import TimingProposal
from vnvoice.subtitle_evidence_store import EPOCH
from vnvoice.completion_checkpoint import _path


def key(snapshot='state', model='modelhash'):
    scope=('source','identity',('small','vi',5,True),'','dialogue',model,123,EPOCH)
    return ('source','identity',snapshot,(scope,'none'),'normal',4000,())


def test_roundtrip_three_kinds(tmp_path):
    cues=[Cue(0,1000,'first'),Cue(2000,3000,'second')]
    k=key(); review=MixedReview(k)
    review.stage(k,'addition',[Cue(1100,1500,'extra')],[ReviewRow(1100,1500,'—','extra')])
    review.stage(k,'content',[(0,'fixed')],[ReviewRow(0,1000,'first','fixed','listen')])
    timing=[TimingProposal(1,2100,3100)]
    review.stage(k,'timing',timing,timing_views(cues,timing))
    assert save_mixed(tmp_path,review)
    restored=restore_mixed(tmp_path,k,cues,4000)
    assert restored.proposals()==review.proposals()
    assert restored.plan(cues,[0,1,2],duration_ms=4000)==review.plan(cues,[0,1,2],duration_ms=4000)
    assert restore_mixed(tmp_path,key('changed'),cues,4000) is None
    assert restore_mixed(tmp_path,key(model='other'),cues,4000) is None
    assert discard_mixed(tmp_path,restored)
    assert restore_mixed(tmp_path,k,cues,4000) is None


def test_empty_group_resume_and_corruption(tmp_path):
    k=key(); review=MixedReview(k); review.stage(k,'addition',[],[])
    assert save_mixed(tmp_path,review)
    assert restore_mixed(tmp_path,k,[],4000).groups=={'addition':()}
    path=_path(tmp_path,'mixed_review',storage_key(tmp_path,k)); path.write_text('{broken')
    assert restore_mixed(tmp_path,k,[],4000) is None


def test_missing_model_fail_closed(tmp_path):
    assert not save_mixed(tmp_path,MixedReview(key(model=None)))


def test_bad_display_data_rejected(tmp_path):
    k=key(); review=MixedReview(k)
    review.stage(k,'content',[(0,'fixed')],[ReviewRow(0,1000,'wrong','fixed')])
    assert save_mixed(tmp_path,review)
    assert restore_mixed(tmp_path,k,[Cue(0,1000,'first')],4000) is None


def test_write_failure_preserves_previous(tmp_path, monkeypatch):
    k=key(); review=MixedReview(k); review.stage(k,'addition',[],[])
    assert save_mixed(tmp_path,review)
    review.stage(k,'timing',[],[])
    def fail(*args): raise OSError('disk')
    monkeypatch.setattr('vnvoice.completion_checkpoint.os.replace',fail)
    assert not save_mixed(tmp_path,review)
    assert restore_mixed(tmp_path,k,[],4000).groups=={'addition':()}


def test_automatic_collection_skips_completed_groups(tmp_path, monkeypatch):
    from test_rc574_edit_recovery import method
    from types import SimpleNamespace as S
    from unittest.mock import Mock
    import vnvoice.speech_workspace as speech
    import vnvoice.subtitle_completion as completion
    import vnvoice.recovery_workspace as recovery
    import vnvoice.subtitle_deep_review as deep
    import vnvoice.subtitle_evidence_store as evidence
    k=key(); pending=MixedReview(k); pending.automatic=True
    cues=[Cue(0,1000,'first')]
    monkeypatch.setattr(speech,'validated_speech_spans',lambda *a:((0,4000),))
    monkeypatch.setattr(completion,'completion_status',lambda *a:{'gaps':[(1000,3000)]})
    monkeypatch.setattr(recovery,'recovery_rows',lambda *a:[(1000,3000,'isolated')])
    monkeypatch.setattr(evidence,'restore_evidence',lambda *a:None)
    monkeypatch.setattr(deep,'plan_evidence_review',lambda *a:{'regions':[(0,0,1000)]})
    ui=S(_mixed_subtitle_review=pending,_speech_map_stamp={'full_scan_attempted':True},video_source_lang=S(text=lambda:'vi'),_video_recovery_context=lambda:('source','identity','state',cues),_video_mixed_key=lambda *a:k,
        _video_project_duration=lambda:4000,_video_deep_review_key=lambda *a:'scope',_video_locked_speaker_rows=lambda *a:set(),
        _video_scan_missing_dialogue=Mock(),_video_run_missing_regions=Mock(),_video_align_existing=Mock(),_video_deep_content_review=Mock(),
        _video_open_mixed_review=Mock(),video_status=Mock(),video_asr_resume=S(isChecked=lambda:True))
    box=Mock(); step=method('_video_collect_mixed_next',QMessageBox=box,PROJECT_DIR=tmp_path)
    step(ui,pending); ui._video_run_missing_regions.assert_called_once(); ui._video_align_existing.assert_not_called()
    pending.finish_recovery_batch(k,0,[Cue(1100,1500,'extra')],[ReviewRow(1100,1500,'—','extra')])
    step(ui,pending); assert ui._video_run_missing_regions.call_args.kwargs["recovery_mode"]=="deep"
    pending.finish_recovery_batch(k,1,[],[])
    step(ui,pending); ui._video_align_existing.assert_called_once_with(collect_auto=True)
    pending.stage(k,'timing',[],[])
    step(ui,pending); ui._video_deep_content_review.assert_called_once_with(collect_auto=True)
    pending.stage(k,'content',[],[])
    step(ui,pending); ui._video_open_mixed_review.assert_called_once(); assert not pending.automatic
    step(ui,pending); ui._video_open_mixed_review.assert_called_once(); box.warning.assert_not_called()


def test_automatic_collection_refuses_stale_snapshot(tmp_path):
    from test_rc574_edit_recovery import method
    from types import SimpleNamespace as S
    from unittest.mock import Mock
    pending=MixedReview(key()); pending.automatic=True
    ui=S(_mixed_subtitle_review=pending,_video_recovery_context=lambda:('source','identity','state',[]),_video_mixed_key=lambda *a:key('changed'),_video_run_missing_regions=Mock())
    box=Mock(); method('_video_collect_mixed_next',QMessageBox=box,PROJECT_DIR=tmp_path)(ui,pending)
    assert not pending.automatic; box.warning.assert_called_once(); ui._video_run_missing_regions.assert_not_called()


def test_staging_defers_continuation_until_worker_stops(tmp_path):
    from test_rc574_edit_recovery import method
    from types import SimpleNamespace as S
    from unittest.mock import Mock
    k=key(); pending=MixedReview(k); pending.automatic=True
    ui=S(_mixed_subtitle_review=pending,_video_recovery_current=lambda *a:True,_video_mixed_key=lambda *a:k,
         video_asr_resume=S(isChecked=lambda:True),video_status=Mock(),_queue_active=True,_video_collect_mixed_next=Mock())
    timer=Mock(); stage=method('_video_stage_mixed',PROJECT_DIR=tmp_path,QTimer=timer)
    assert stage(ui,'addition',[],[],'source','identity','state',[])
    assert restore_mixed(tmp_path,k,[],4000).groups=={'addition':()}
    ui._video_collect_mixed_next.assert_not_called(); timer.singleShot.assert_not_called()
    ui._subtitle_completion_pending(); ui._video_collect_mixed_next.assert_called_once_with(pending)
