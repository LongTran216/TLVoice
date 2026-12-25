from pathlib import Path
from vnvoice.subtitle_acceptance import current_evidence, update_evidence, acceptance_report
from vnvoice.video_tools import Cue
from dataclasses import replace

def test_edit_and_insert_preserve_unchanged():
    cues=[Cue(0,1000,'a'),Cue(3000,4000,'b'),Cue(6000,7000,'c')]
    ledger=update_evidence(None,'source',cues,{0:'match',1:'addition',2:'unknown'})
    changed=[cues[0],replace(cues[1],text='bb'),cues[2]]
    assert current_evidence(ledger,'source',changed)=={0:'match',2:'unknown'}
    inserted=[Cue(0,100,'new'),*cues[1:]]
    assert current_evidence(ledger,'source',inserted)=={1:'addition',2:'unknown'}
    assert current_evidence(ledger,'other',cues)=={}

def test_context_change_invalidates_neighbor():
    cues=[Cue(1000,2000,'a'),Cue(3000,4000,'b')]
    ledger=update_evidence(None,1,cues,{0:'match',1:'match'})
    assert current_evidence(ledger,1,[cues[0],Cue(2100,4000,'b')])=={}

def test_unordered_preserves_original_row_identity():
    cues=[Cue(1000,2000,'a'),Cue(0,500,'b')]
    assert current_evidence(update_evidence(None,1,cues,{0:'match'}),1,cues)=={0:'match'}

def test_report_never_claims_acceptance():
    plan=dict(timing=[],protected=[],eligible=0)
    audit=dict(error_count=0,warning_count=0)
    assert 'Quét bản đồ' in acceptance_report(dict(gaps=None),plan,{},audit,0)
    assert 'chưa có bằng chứng' in acceptance_report(dict(gaps=[],total_ms=0),plan,{},audit,0)
    assert 'Nghe đối chiếu cuối' in acceptance_report(dict(gaps=[],total_ms=1000),plan,{0:'match'},audit,1)

def test_full_review_records_evidence_and_rejects_stale_configuration(tmp_path):
    from test_rc574_edit_recovery import method
    from types import SimpleNamespace as S
    from unittest.mock import Mock
    p=tmp_path/'video.mp4'; p.write_bytes(b'video')
    cues=[Cue(0,1000,'a'),Cue(2000,3000,'b')]
    ui=S(video_source=S(text=lambda:str(p)),_video_collect_cues=lambda:cues,
         pro_timeline=S(canvas=S(locked=False)),_queue_active=False,queue=[],
         _video_locked_speaker_rows=lambda *a:set(),_video_project_duration=lambda:4000,
         video_asr_model=S(currentData=lambda:'small'),video_source_lang=S(text=lambda:'vi'),
         video_asr_beam=S(value=lambda:5),video_asr_glossary=S(text=lambda:''),video_asr_resume=S(isChecked=lambda:False),
         _subtitle_table_state=lambda:'state',_video_deep_review_key=Mock(return_value='key'),
         _video_recovery_current=Mock(return_value=True),_video_recognize_regions_done=Mock(),enqueue=Mock())
    box=Mock();box.Yes=1;box.question.return_value=1
    method('_video_recognize_region',QMessageBox=box,PROJECT_DIR=tmp_path,Path=Path)(ui,all_rows=True)
    box.warning.assert_not_called();ui.enqueue.assert_called_once()
    done=ui.enqueue.call_args.kwargs['success'];ui._video_deep_review_key.return_value='changed'
    done([(0,'a')]);ui._video_recognize_regions_done.assert_not_called()
    ui._video_deep_review_key.return_value='key';done([(0,'a'),(1,'bc')])
    assert current_evidence(ui._deep_review_ledger,'key',cues)=={0:'match',1:'addition'}
