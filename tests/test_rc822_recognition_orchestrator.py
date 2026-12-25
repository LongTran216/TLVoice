from vnvoice.completion_pipeline import CompletionPipeline, save_pipeline, restore_pipeline
import pytest

@pytest.mark.parametrize('before,after,changed,expected',[(100,68,False,True),(100,100,False,False),(100,101,False,False),(32,0,False,False),(100,68,True,False)])
def test_progress_gate(before,after,changed,expected):
    run=CompletionPipeline()
    assert run.continue_content(before,after,changed=changed,elapsed=1.5)==expected
    assert run.content_batches==1 and run.content_elapsed==1.5

def test_session_limit(tmp_path):
    run=CompletionPipeline()
    assert run.continue_content(150,118,elapsed=1)
    assert run.continue_content(118,86,elapsed=2)
    assert not run.continue_content(86,54,elapsed=3)
    assert run.content_elapsed==6
    run.mark('deep',elapsed=run.content_elapsed)
    assert save_pipeline(tmp_path,'a'*64,run)
    resumed=restore_pipeline(tmp_path,'a'*64)
    assert resumed.content_batches==0 and resumed.content_elapsed==0
    assert resumed.reopen_content()

def test_dispatch_multiple_batches(tmp_path):
    from test_rc574_edit_recovery import method
    from unittest.mock import Mock
    from types import SimpleNamespace as S
    from vnvoice.video_tools import Cue
    from vnvoice.subtitle_acceptance import update_evidence
    from vnvoice.media_integrity import source_signature
    from vnvoice.subtitle_evidence_store import review_scope
    source=tmp_path/'v.mp4'; source.write_bytes(b'video'); identity=source_signature(source)
    evidence_key=review_scope(str(source),identity,('small','vi',5,True),'','dialogue')
    scope=((evidence_key,'none'),'normal'); cues=[Cue(i*2000,i*2000+1000,'hello') for i in range(100)]
    spans=[(c.start_ms,c.end_ms) for c in cues]; key='a'*64
    timer=Mock(); box=Mock(); run=CompletionPipeline(['timing'])
    ui=S(video_source_lang=S(text=lambda:'vi'),_speech_map_stamp={'mode':'adaptive'},_queue_active=False,queue=[],_video_recovery_current=Mock(return_value=True),_recognition_content=lambda:'dialogue',_video_collect_cues=lambda:cues,_video_pipeline_context=lambda *a:(spans,scope,key),_video_locked_speaker_rows=lambda *a:set(),_video_project_duration=lambda:200000,video_asr_resume=S(isChecked=lambda:True),_subtitle_table_state=lambda:'state',video_status=Mock(),_video_deep_content_review=Mock(),_video_pipeline_step=Mock(),_video_offer_completion=Mock())
    step=method('_video_pipeline_step',PROJECT_DIR=tmp_path,QTimer=timer,QMessageBox=box)
    for batch in range(3):
        step(ui,run,str(source),identity,'state',scope)
        kw=ui._video_deep_content_review.call_args.kwargs
        assert kw['auto_continue']==bool(batch)
        ui._deep_review_ledger=update_evidence(getattr(ui,'_deep_review_ledger',None),evidence_key,cues,{i:'match' for i in range(batch*32,(batch+1)*32)})
        kw['on_complete'](); kw['on_complete']() # duplicate callback must not spend budget
        assert run.content_batches==batch+1
        assert ('deep' in run.completed)==(batch==2)
    step(ui,run,str(source),identity,'state',scope)
    ui._video_offer_completion.assert_called_once()
    box.warning.assert_not_called()


def test_budget_not_reopened_in_same_session():
    run=CompletionPipeline(['timing'])
    for n in range(3): run.continue_content(120-n*32,88-n*32)
    assert run.next_stage({'stage':'verify','gaps':[]},has_cues=True,needs_content=True)=='finish'


@pytest.mark.parametrize('auto_continue',[False,True])
def test_only_first_batch_requires_dispatch_confirmation(tmp_path,auto_continue):
    from test_rc574_edit_recovery import method
    from unittest.mock import Mock
    from types import SimpleNamespace as S
    from vnvoice.video_tools import Cue
    from vnvoice.media_integrity import source_signature
    p=tmp_path/'v.mp4'; p.write_bytes(b'video'); sig=source_signature(p)
    cues=[Cue(0,1000,'hello'),Cue(2000,3000,'world')]
    ui=S(_video_recovery_context=lambda:(str(p),sig,'state',cues),_recognition_content=lambda:'dialogue',
         video_asr_model=S(currentData=lambda:'small'),video_source_lang=S(text=lambda:'en'),
         video_asr_beam=S(value=lambda:5),video_asr_glossary=S(text=lambda:''),video_asr_resume=S(isChecked=lambda:False),
         _video_project_duration=lambda:4000,_video_locked_speaker_rows=lambda *a:set(),
         _video_recovery_current=Mock(return_value=True),_video_deep_review_key=Mock(return_value='key'),
         _video_recognize_regions_done=Mock(return_value=False),enqueue=Mock(),video_status=Mock())
    box=Mock(); box.Yes=1; box.question.return_value=1
    advance=Mock()
    method('_video_deep_content_review',QMessageBox=box,PROJECT_DIR=tmp_path)(ui,on_complete=advance,auto_continue=auto_continue)
    box.warning.assert_not_called()
    assert box.question.call_count==int(not auto_continue)
    if not auto_continue: assert 'tối đa 3 nhóm' in box.question.call_args.args[2]
    receipt=ui.enqueue.call_args.kwargs['success']([(0,'hello'),(1,'new world')])
    assert receipt['disposition']=='not_applied' and receipt['outcome']=='needs_review'
    assert getattr(ui,'_subtitle_completion_pending',None) is None
    assert getattr(ui,'_deep_review_ledger',None) is None
    ui._video_recognize_regions_done.assert_called_once()
    advance.assert_not_called() # declining the modal review blocks continuation
