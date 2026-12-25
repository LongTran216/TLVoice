from types import SimpleNamespace
from unittest.mock import Mock
import threading
import pytest
from vnvoice import gap_batch_asr, deep_gap_recovery, independent_gap_review
from vnvoice.selected_gap_recovery import selected_batches,run_selected
from vnvoice.video_tools import Cue
from vnvoice.recovery_policy import TOTAL_LIMITS

def windows(n):
    return [(i*4000+1000,i*4000+2000) for i in range(n)]

def test_599_targets_scheduled_without_loss():
    rows=windows(599)
    batches=list(selected_batches(rows))
    assert len(batches)==75
    assert [r for batch in batches for r in batch]==rows
    assert all(len(batch)<=8 and sum(b-a for a,b in batch)<=30000 for batch in batches)

@pytest.mark.parametrize('mode', ['fast','balanced','deep'])
def test_all_batches_share_model_and_reserve_context(monkeypatch,mode):
    regions=windows(599); model=object(); stream=object(); calls=[]; progress=[]
    def packed(m,f,batch,lang,opts,cancel,progress,folder,*,retry,budget):
        assert m is model and f is stream and not retry
        calls.append(('packed',batch))
        assert budget.claim(1)
        progress(1,1,'primary')
        return gap_batch_asr.PackedGapReview([Cue(*r,'one') for r in batch[::2]],dict(calls=1,elapsed_seconds=.1,remaining=len(batch)//2))
    def deep(m,f,batch,primary,lang,opts,cancel,progress,*,checkpoint,mode,budget,preserve_target_boundaries):
        assert m is model and f is stream and preserve_target_boundaries
        assert budget.claim(1)
        calls.append(('deep',batch)); progress(1,1,'context')
        return deep_gap_recovery.DeepGapReview(list(primary)+[Cue(*r,'two') for r in batch[1::2]],dict(calls=1,checked=len(batch),remaining=0))
    monkeypatch.setattr(gap_batch_asr,'recognize_packed',packed)
    monkeypatch.setattr(deep_gap_recovery,'recover_residual',deep)
    out=run_selected(model,stream,regions,'zh',{},mode,progress=lambda a,b,c:progress.append(a))
    assert [r for typ,batch in calls if typ=='packed' for r in batch]==regions
    assert len(out)==(300 if mode=='fast' else 599)
    assert out.selection_report['remaining']==(299 if mode=='fast' else 0)
    assert out.selection_report['scheduled']==599
    assert progress==sorted(progress) and progress[-1]==100
    assert out.recovery_budget_report['call_limit']==75*TOTAL_LIMITS[mode][0]
    assert out.recovery_budget_report['calls']==75*(1 if mode=='fast' else 2)
    assert not out.recovery_attempt_complete

def test_independent_single_model_handoff_and_preserves_metadata(monkeypatch):
    calls=[]
    p=gap_batch_asr.PackedGapReview([],dict(calls=0,elapsed_seconds=0,remaining=8))
    def deep(*a,**kw):
        return deep_gap_recovery.DeepGapReview([Cue(*a[2][0],'one')],{'conflict_verification':{'replacement_proposals':[{'expected_text':'one'}]},'verified_strategy_scope':'scope','verified_strategy_candidates':[{'id':'x'}]})
    def independent(f,regions,result,*a,**kw):
        calls.append('verify')
        assert len(regions)==10 and kw['budget'].call_limit<=96
        return independent_gap_review.GapReview(result,{'approximate':[]})
    monkeypatch.setattr(gap_batch_asr,'recognize_packed',lambda *a,**kw:p)
    monkeypatch.setattr(deep_gap_recovery,'recover_residual',deep)
    monkeypatch.setattr(independent_gap_review,'independent_review',independent)
    from vnvoice import acoustic_rescue
    monkeypatch.setattr(acoustic_rescue,'rescue',lambda *a,**kw:([],dict(calls=0,proposals=0,deferred=0,targets=[])))
    out=run_selected(object(),object(),windows(10),'zh',{},'deep',verifier='sensevoice',release_model=lambda:calls.append('released'))
    assert calls==['released','verify']
    assert len(out.deep_report['conflict_verification']['replacement_proposals'])==2
    assert out.deep_report['verified_strategy_scope']=='scope'
    assert out.selection_report['remaining']==8

def test_cancel_before_next_batch(monkeypatch):
    stop=threading.Event()
    def packed(*a,**kw):
        stop.set()
        return gap_batch_asr.PackedGapReview([],dict(calls=0,elapsed_seconds=0))
    mock=Mock(side_effect=packed); monkeypatch.setattr(gap_batch_asr,'recognize_packed',mock)
    with pytest.raises(InterruptedError):
        run_selected(None,None,windows(20),'zh',{},'fast',cancel=stop)
    assert mock.call_count==1

def test_dialog_selects_only_missing_and_exhaustive(qt_app=None):
    from PySide6.QtWidgets import QApplication,QWidget,QPushButton
    from vnvoice.recovery_workspace_dialog import RecoveryWorkspaceDialog
    app=QApplication.instance() or QApplication([])
    parent=QWidget()
    rows=[(100,500,'edge'),(1000,1500,'isolated'),(2000,2500,'edge'),(3000,3500,'isolated')]
    dialog=RecoveryWorkspaceDialog(parent,rows,lambda *a:None)
    button=next(b for b in dialog.findChildren(QPushButton) if b.text()=='Chỉ chọn vùng nghi thiếu')
    button.click()
    assert dialog.selection()==([(1000,1500),(3000,3500)],'deep')
    assert dialog.exhaustive()
    dialog.process_all.setChecked(False); assert not dialog.exhaustive()
    assert dialog.indices()=={1,3}
    dialog.close();parent.close()

def test_risk_dialog_shows_reason_and_excludes_protected():
    from PySide6.QtWidgets import QApplication,QWidget,QPushButton,QLabel
    from vnvoice.cue_risk_dialog import RiskDialog
    app=QApplication.instance() or QApplication([])
    parent=QWidget()
    cues=[Cue(0,500,'a'),Cue(1000,1500,'b')]
    rows=[(0,'Văn bản','Nghi thiếu',True),(1,'Văn bản','Nghi thiếu',False)]
    blocked=RiskDialog(parent,cues,rows,lambda c:None,False,'Chọn ngôn ngữ nguồn cụ thể')
    assert any(x.text()=='Chọn ngôn ngữ nguồn cụ thể' for x in blocked.findChildren(QLabel))
    blocked.close()
    dialog=RiskDialog(parent,cues,rows,lambda c:None,True)
    buttons={b.text():b for b in dialog.findChildren(QPushButton)}
    assert not buttons['Kiểm chứng đã chọn'].isEnabled()
    buttons['Chọn toàn bộ'].click()
    assert buttons['Kiểm chứng đã chọn'].isEnabled()
    buttons['Kiểm chứng đã chọn'].click()
    assert dialog.request==('verify',{1})
    dialog.close();parent.close()

def test_worker_reuses_one_pcm_model_and_preserves_source_guard(tmp_path,monkeypatch):
    from vnvoice import dialogue_recovery,decoded_audio_cache,model_manager,region_asr,selected_gap_recovery
    from test_rc356_deep_recall import wav
    p=wav(tmp_path/'source.wav'); model=Mock()
    prepare=Mock(side_effect=lambda src,dst,**kw:dst.write_bytes(p.read_bytes()) and {})
    model_factory=Mock(return_value=model)
    monkeypatch.setattr(decoded_audio_cache,'prepare_audio',prepare)
    monkeypatch.setattr(model_manager,'inspect_model',lambda *a:{'ready':True,'path':str(tmp_path/'model')})
    monkeypatch.setattr(region_asr,'_LazyRegionModel',model_factory)
    def packed(*a,**kw):
        assert a[0].model is model
        return gap_batch_asr.PackedGapReview([Cue(x,y,'word') for x,y in a[2]],dict(calls=0,elapsed_seconds=0,remaining=0))
    monkeypatch.setattr(gap_batch_asr,'recognize_packed',packed)
    regions=[(i*500,i*500+200) for i in range(18)]
    result=dialogue_recovery.recognize_timeline_regions.__wrapped__(p,regions,'zh','small',recovery_mode='fast',all_selected=True)
    assert result.selection_report['scheduled']==18 and result.selection_report['batches']==3
    assert len(result)==18 and result.selection_report['remaining']==0
    assert prepare.call_count==model_factory.call_count==1
    model.close.assert_called_once_with(retain=True)
