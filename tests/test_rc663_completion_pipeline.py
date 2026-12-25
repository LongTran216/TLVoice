from vnvoice.completion_pipeline import CompletionPipeline, pipeline_key, save_pipeline, restore_pipeline
from vnvoice.video_tools import Cue
import pytest


def test_bounded_workflow_rechecks_gaps_after_timing():
    run=CompletionPipeline()
    assert run.next_stage({'stage':'scan'},has_cues=True)=='scan'
    run.mark('scan')
    status={'stage':'recover','gaps':[(100,300)]}
    assert run.next_stage(status,has_cues=True,edge_only=True)=='timing'
    run.mark('timing')
    assert run.next_stage(status,has_cues=True)=='recover'
    run.mark('recover')
    assert run.next_stage(status,has_cues=True)=='deep'
    run.mark('deep')
    assert run.next_stage(status,has_cues=True)=='finish'
    with pytest.raises(ValueError): run.mark('recover')


def test_resolved_boundary_skips_recovery_and_pending_timing_first():
    run=CompletionPipeline()
    assert run.next_stage({'stage':'recover','gaps':[(0,100)]},has_cues=True,pending_timing=True)=='timing'
    run.mark('timing')
    assert run.next_stage({'stage':'verify','gaps':[]},has_cues=True)=='deep'
    assert run.next_stage({'stage':'verify','gaps':[]},has_cues=True,needs_content=False)=='finish'


def test_scan_failure_no_loop_and_no_cues():
    run=CompletionPipeline(['scan'])
    assert run.next_stage({'stage':'scan'},has_cues=False)=='finish'
    assert run.next_stage({'stage':'recover','gaps':[(0,100)]},has_cues=False)=='recover'
    run.mark('recover')
    assert run.next_stage({'stage':'recover','gaps':[(0,100)]},has_cues=False)=='finish'


def test_checkpoint_snapshot_binding(tmp_path):
    scope=(('source','identity',('small',),'','dialogue',('model',),123,'epoch'),'none')
    cues=[Cue(0,1000,'old')]
    key=pipeline_key(scope,cues,[(0,1000)],1000,'normal',set())
    assert save_pipeline(tmp_path,key,CompletionPipeline(['scan','timing']))
    assert restore_pipeline(tmp_path,key).completed==['scan','timing']
    for k in [pipeline_key(scope,[Cue(0,1000,'new')],[(0,1000)],1000,'normal',set()),pipeline_key(scope,cues,[(0,1000)],1000,'normal',{0}),pipeline_key(scope,cues,[],1000,'normal',set())]:
        assert restore_pipeline(tmp_path,k).completed==[]
    p=tmp_path/'subtitle_completion'/'pipeline'/(key+'.json');p.write_text('{}')
    assert restore_pipeline(tmp_path,key).completed==[]


def test_dispatcher_advances_only_after_explicit_callback(tmp_path):
    from test_rc574_edit_recovery import method
    from unittest.mock import Mock
    from types import SimpleNamespace as S
    from vnvoice.media_integrity import source_signature
    from vnvoice.subtitle_evidence_store import review_scope
    source=tmp_path/'video.mp4'; source.write_bytes(b'video'); identity=source_signature(source)
    evidence_key=review_scope(str(source),identity,('small','vi',5,True),'','dialogue')
    scope=((evidence_key,'none'),'normal')
    cues=[Cue(0,1000,'hello')]; spans=[(0,1000)]
    key=pipeline_key(scope[0],cues,spans,4000,scope[1],set())
    timer=Mock(); box=Mock(); run=CompletionPipeline()
    ui=S(video_source_lang=S(text=lambda:'vi'),_speech_map_stamp={'mode':'adaptive'},_queue_active=False,queue=[],_video_recovery_current=Mock(return_value=True),_recognition_content=lambda:'dialogue',_video_collect_cues=lambda:cues,_video_pipeline_context=lambda *a:(spans,scope,key),_video_locked_speaker_rows=lambda *a:set(),_video_project_duration=lambda:4000,video_asr_resume=S(isChecked=lambda:True),_subtitle_table_state=lambda:'state',video_status=Mock(),_video_align_existing=Mock(),_video_deep_content_review=Mock(),_video_pipeline_step=Mock(),_video_offer_completion=Mock())
    step=method('_video_pipeline_step',PROJECT_DIR=tmp_path,QTimer=timer,QMessageBox=box)
    step(ui,run,str(source),identity,'state',scope)
    box.warning.assert_not_called(); ui._video_align_existing.assert_called_once()
    assert run.completed==[]; timer.singleShot.assert_not_called()
    callback=ui._video_align_existing.call_args.kwargs['on_complete']
    ui._queue_active=True; callback(); assert run.completed==[]
    ui._queue_active=False; callback(); assert run.completed==['timing']; timer.singleShot.assert_called_once()
    step(ui,run,str(source),identity,'state',scope)
    ui._video_deep_content_review.assert_called_once(); assert run.completed==['timing']
