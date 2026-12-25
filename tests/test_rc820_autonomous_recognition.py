from vnvoice.subtitle_deep_review import plan_review
from vnvoice.video_tools import Cue
import itertools


def test_priority_is_independent_of_table_order():
    cues=[Cue(0,1000,'normal'),Cue(2000,3000,'normal'),Cue(4000,5000,'normal'),Cue(6000,8000,'a')]
    spans=[(c.start_ms,c.end_ms) for c in cues]
    expected=plan_review(cues,spans,9000,limit=2)['regions']
    assert [i for i,_,_ in expected]==[0,3]
    for perm in itertools.permutations(range(4)):
        actual=plan_review([cues[i] for i in perm],spans,9000,limit=2)['regions']
        assert [(perm[i],a,b) for i,a,b in actual]==expected


def test_partial_callback_does_not_advance(tmp_path):
    from test_rc574_edit_recovery import method
    from unittest.mock import Mock
    from types import SimpleNamespace as S
    from vnvoice.media_integrity import source_signature
    from vnvoice.subtitle_acceptance import current_evidence
    p=tmp_path/'v.mp4'; p.write_bytes(b'video'); sig=source_signature(p)
    cues=[Cue(0,1000,'hello'),Cue(2000,3000,'world')]
    ui=S(_video_recovery_context=lambda:(str(p),sig,'state',cues),_recognition_content=lambda:'dialogue',
         video_asr_model=S(currentData=lambda:'small'),video_source_lang=S(text=lambda:'en'),
         video_asr_beam=S(value=lambda:5),video_asr_glossary=S(text=lambda:''),video_asr_resume=S(isChecked=lambda:False),
         _video_project_duration=lambda:4000,_video_locked_speaker_rows=lambda *a:set(),
         _video_recovery_current=Mock(return_value=True),_video_deep_review_key=Mock(return_value='key'),
         _video_recognize_regions_done=Mock(return_value=True),enqueue=Mock(),video_status=Mock())
    box=Mock(); box.Yes=1; box.question.return_value=1
    advance=Mock(); method('_video_deep_content_review',QMessageBox=box,PROJECT_DIR=tmp_path)(ui,on_complete=advance)
    box.warning.assert_not_called()
    receipt=ui.enqueue.call_args.kwargs['success']([(0,'hello')])
    assert receipt['outcome']=='incomplete' and receipt['done']==1
    assert getattr(ui,'_subtitle_completion_pending',None) is None
    ui._video_recognize_regions_done.assert_not_called()
    advance.assert_not_called()
    assert current_evidence(ui._deep_review_ledger,'key',cues)=={0:'match'}
    assert '1 câu chưa trả kết quả' in ui.video_status.setText.call_args.args[0]
    method('_video_deep_content_review',QMessageBox=box,PROJECT_DIR=tmp_path)(ui,on_complete=advance)
    ui.enqueue.call_args.kwargs['success']([(1,'world')]); ui._subtitle_completion_pending()
    advance.assert_called_once()


def test_worker_rejects_incomplete_batch(tmp_path,monkeypatch):
    import wave, shutil, pytest
    from vnvoice import region_asr, model_manager, decoded_audio_cache
    source=tmp_path/'source.wav'
    with wave.open(str(source),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes(bytes(16000*2*4))
    monkeypatch.setattr(model_manager,'inspect_model',lambda *_:dict(ready=True,path=str(tmp_path/'model')))
    monkeypatch.setattr(decoded_audio_cache,'prepare_audio',lambda src,dst,**kw:shutil.copyfile(src,dst))
    def incomplete(*args,**kwargs):
        kwargs['chunk_callback'](0,16000,[])
    monkeypatch.setattr(region_asr,'transcribe',incomplete)
    with pytest.raises(RuntimeError,match='Thiếu kết quả nhóm kiểm chứng'):
        region_asr.recognize_cue_regions.__wrapped__(source,[(0,0,1000),(1,2000,3000)],'en','small')
