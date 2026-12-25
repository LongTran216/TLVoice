from vnvoice.subtitle_completion import CompletionRun, completion_status
from vnvoice.video_tools import Cue


def test_priority_budget_and_no_repeat():
    spans=[(0,1000),(2000,12000),(13000,23000)]
    run=CompletionRun(max_target_ms=10000)
    windows,reason=run.plan(spans,[],24000)
    assert windows==((2000,12000),) and reason=='recover'
    cues=[Cue(2000,7000,'approved')]
    assert run.plan(spans,cues,24000)==(((13000,23000),),'recover')
    assert run.plan(spans,cues+[Cue(13000,23000,'approved')],24000)==((),'budget')


def test_no_progress_and_evidence_missing():
    run=CompletionRun()
    assert run.plan(None,[],1000)==((),'scan')
    assert run.plan([(0,1000)],[],1000)[1]=='recover'
    assert run.plan([(0,1000)],[],1000)==((),'no_progress')
    assert run.plan([(0,1000)],[Cue(0,1000,'ok')],1000)==((),'verify')


def test_preserve_existing_and_locked_placeholder():
    cues=[Cue(1000,2000,'old'),Cue(3000,4000,'Phụ đề mới',speaker='A')]
    assert completion_status([(0,5000)],cues)['missing_ms']==3000
    assert CompletionRun().plan([(0,5000)],cues,5000)[0]==((0,1000),(2000,3000),(4000,5000))


def test_many_small_windows_bounded():
    spans=[(i*1000,i*1000+200) for i in range(100)]
    run=CompletionRun()
    windows,_=run.plan(spans,[],100000)
    assert len(windows)==12
    assert sum(b-a for a,b in windows)<=45000


def test_long_target_budget_and_residual():
    run=CompletionRun()
    spans=[(0,100000)]
    first,_=run.plan(spans,[],100000)
    assert sum(b-a for a,b in first)==45000
    cues=[Cue(0,1000,'approved')]
    second,_=run.plan(spans,cues,100000)
    assert sum(b-a for a,b in second)==45000
    assert all(b<=x or y<=a for a,b in first for x,y in second)


def test_gui_routes_only_current_and_stops_without_dispatch(tmp_path):
    from test_rc574_edit_recovery import method
    from unittest.mock import Mock
    from types import SimpleNamespace as S
    from vnvoice.media_integrity import source_signature
    from vnvoice.speech_workspace import build_speech_map
    source=tmp_path/'video.mp4'; source.write_bytes(b'video')
    sig=source_signature(source)
    stamp=build_speech_map(dict(schema=1,sample_rate=16000,mode='gap_scan',duration_seconds=4,speech_spans=[(16000,32000)]),source,sig)
    run=CompletionRun(); run.settings=('small','vi',5,True)
    ui=S(_queue_active=False,queue=[],_video_recovery_current=Mock(return_value=True),_recognition_content=lambda:'dialogue',_video_auto_completion_settings=lambda:run.settings,_video_collect_cues=lambda:[],_speech_map_stamp=stamp,_video_project_duration=lambda:4000,video_status=Mock(),_video_run_missing_regions=Mock(),_video_scan_missing_dialogue=Mock(),_video_offer_completion=Mock())
    ui._video_pipeline_context=lambda *a:(None,None,'a'*64)
    ui.video_asr_resume=Mock(); ui.video_asr_resume.isChecked.return_value=True
    box=Mock(); step=method('_video_auto_completion',QMessageBox=box,PROJECT_DIR=tmp_path)
    step(ui,run,str(source),sig,'state')
    ui._video_run_missing_regions.assert_called_once_with(((1000,2000),),str(source),sig,'state',[],packed=True,recovery_mode='balanced',completion_run=run)
    step(ui,run,str(source),sig,'state')
    assert ui._video_run_missing_regions.call_count==1
    ui._video_offer_completion.assert_called_once()
    box.warning.assert_not_called()
    ui._queue_active=True
    step(ui,run,str(source),sig,'state')
    assert ui._video_run_missing_regions.call_count==1


def test_gui_scans_missing_map_only_once(tmp_path):
    from test_rc574_edit_recovery import method
    from unittest.mock import Mock
    from types import SimpleNamespace as S
    run=CompletionRun(); run.settings=()
    ui=S(_queue_active=False,queue=[],_video_recovery_current=lambda *a:True,_recognition_content=lambda:'dialogue',_video_auto_completion_settings=lambda:(),_video_collect_cues=lambda:[],_video_project_duration=lambda:4000,video_status=Mock(),_video_run_missing_regions=Mock(),_video_scan_missing_dialogue=Mock())
    box=Mock(); step=method('_video_auto_completion',QMessageBox=box)
    step(ui,run,str(tmp_path/'v.mp4'),None,'state')
    step(ui,run,str(tmp_path/'v.mp4'),None,'state')
    ui._video_scan_missing_dialogue.assert_called_once_with(completion_run=run)
    ui._video_run_missing_regions.assert_not_called()
    box.warning.assert_not_called()
