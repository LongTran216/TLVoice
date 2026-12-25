from vnvoice.subtitle_deep_review import plan_review,evidence_results
from vnvoice.video_tools import Cue
import pytest

def test_priority_and_budget():
    cues=[Cue(i*6000,i*6000+5000,'một câu bình thường') for i in range(40)]
    cues[-1].text='a'
    spans=[(c.start_ms,c.end_ms) for c in cues]
    p=plan_review(cues,spans,240000,limit=2,budget_ms=11400)
    assert {i for i,_,_ in p['regions']}=={0,39}
    assert p['seconds']==10 and p['remaining']==38
    assert 39 not in {i for i,_,_ in plan_review(cues,spans,240000,checked={39})['regions']}

def test_timing_protected_and_bounds():
    cues=[Cue(0,1000,'a'),Cue(500,1500,'b'),Cue(2000,3000,'c'),Cue(4000,5000,'d'),Cue(6000,7000,'e')]
    p=plan_review(cues,[],6500,locked={2})
    assert p['timing']==[0,1,4] and p['protected']==[2] and p['regions']==[(3,4000,5000)]

def test_evidence():
    cues=[Cue(0,1000,'xin chào'),Cue(1000,2000,'你好'),Cue(2000,3000,'abc'),Cue(3000,4000,'a')]
    regions=[(i,c.start_ms,c.end_ms) for i,c in enumerate(cues)]
    assert evidence_results(cues,regions,[(0,'Xin chào!'),(1,'你们好'),(2,'xyz'),(3,'')])=={0:'match',1:'addition',2:'change',3:'unknown'}
    assert evidence_results(cues,regions,[])=={}
    with pytest.raises(ValueError): evidence_results(cues,regions,[(0,'a'),(0,'b')])
    with pytest.raises(ValueError): evidence_results(cues,regions,[(7,'a')])

def test_dialog_layout_contract():
    from pathlib import Path
    src=(Path(__file__).parents[1]/'src/vnvoice/subtitle_completion_dialog.py').read_text()
    assert 'QScrollArea' in src and 'setWordWrap(True)' in src and 'horizontalAdvance(label)' in src

def test_priority_review_callback_guards(tmp_path):
    from test_rc574_edit_recovery import method
    from unittest.mock import Mock
    from types import SimpleNamespace as S
    from vnvoice.media_integrity import source_signature
    p=tmp_path/'v.mp4'; p.write_bytes(b'video'); sig=source_signature(p)
    cues=[Cue(0,1000,'xin chào'),Cue(2000,3000,'abc')]
    ui=S(_video_recovery_context=lambda:(str(p),sig,'state',cues),_recognition_content=lambda:'dialogue',
         video_asr_model=S(currentData=lambda:'small'),video_source_lang=S(text=lambda:'vi'),
         video_asr_beam=S(value=lambda:5),video_asr_glossary=S(text=lambda:''),video_asr_resume=S(isChecked=lambda:False),
         _video_project_duration=lambda:4000,_video_locked_speaker_rows=lambda *a:set(),
         _video_recovery_current=Mock(return_value=True),_video_deep_review_key=Mock(return_value='key'),
         _video_recognize_regions_done=Mock(),enqueue=Mock(),video_status=Mock())
    box=Mock(); box.Yes=1; box.question.return_value=1
    method('_video_deep_content_review',QMessageBox=box,PROJECT_DIR=tmp_path)(ui)
    box.warning.assert_not_called(); ui.enqueue.assert_called_once()
    done=ui.enqueue.call_args.kwargs['success']
    ui._video_recovery_current.return_value=False; done([(0,'xin chào')]); ui._video_recognize_regions_done.assert_not_called()
    ui._video_recovery_current.return_value=True; done([(0,'xin chào'),(1,'abcd')]); ui._video_recognize_regions_done.assert_called_once()
    from vnvoice.subtitle_acceptance import current_evidence
    assert current_evidence(ui._deep_review_ledger,'key',cues)=={0:'match',1:'addition'}
    ui.enqueue.reset_mock(); method('_video_deep_content_review',QMessageBox=box,PROJECT_DIR=tmp_path)(ui)
    ui.enqueue.assert_not_called()


def test_review_dialog_actions_are_guarded(tmp_path,monkeypatch):
    from test_rc574_edit_recovery import method
    from unittest.mock import Mock
    from types import SimpleNamespace as S
    from vnvoice.media_integrity import source_signature
    import sys
    p=tmp_path/'v.mp4'; p.write_bytes(b'video'); sig=source_signature(p)
    dialog=Mock(); dialog.action='deep'; dialog.exec.return_value=1
    ctor=Mock(return_value=dialog)
    monkeypatch.setitem(sys.modules,'vnvoice.subtitle_completion_dialog',S(SubtitleCompletionDialog=ctor))
    ui=S(_video_recovery_context=lambda:(str(p),sig,'state',[Cue(0,1000,'abc')]),_video_project_duration=lambda:4000,
         _recognition_content=lambda:'dialogue',_video_deep_review_key=lambda *a:'key',_video_locked_speaker_rows=lambda *a:set(),
         _video_recovery_current=Mock(return_value=False),video_asr_resume=S(isChecked=lambda:False),
         video_asr_model=S(currentData=lambda:'small'),video_source_lang=S(text=lambda:'zh'))
    for name in ('_video_start_mixed_auto','_video_start_mixed_review','_video_start_completion_pipeline','_video_recognize_all_missing','_video_start_auto_completion','_video_deep_content_review','_video_completion_content','_video_align_existing','_video_audit_subtitles','_video_export_subtitles'):
        setattr(ui,name,Mock())
    box=Mock(); fn=method('_video_subtitle_completion',QMessageBox=box,QDialog=S(Accepted=1),PROJECT_DIR=tmp_path)
    fn(ui); box.warning.assert_not_called(); ui._video_deep_content_review.assert_not_called()
    assert {a[0] for a in ctor.call_args.args[-1]}=={'mixed_auto','mixed_start','pipeline','recover','auto','deep','full','timing','audit','export','scan_full'}
    ui._video_recovery_current.return_value=True; fn(ui); ui._video_deep_content_review.assert_called_once()
