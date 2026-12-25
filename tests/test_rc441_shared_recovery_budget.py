import wave
from types import SimpleNamespace as S
import numpy as np
from vnvoice.recovery_policy import RecoveryLedger, DecodeBudget
from vnvoice import dialogue_recovery as dr, decoded_audio_cache, model_manager, region_asr, chinese_asr, region_model_cache
from vnvoice.independent_gap_review import independent_review
from vnvoice.deep_gap_recovery import recover_residual
from test_rc342_acoustic_planning import write
from test_rc359_independent_gap import Recognizer


def test_ledger_caps_and_unused_capacity():
    ledger=RecoveryLedger('balanced')
    first=ledger.stage(12,60)
    for _ in range(12): assert first.claim(5)
    ledger.commit('packed',first)
    second=ledger.stage(12,60)
    assert (second.call_limit,second.audio_limit)==(6,30)
    for _ in range(6): assert second.claim(5)
    assert not second.claim(.1)
    ledger.commit('deep',second)
    assert ledger.report()['calls']==18 and ledger.report()['audio_seconds']==90
    assert not ledger.stage(32,120).claim(1)


def test_deep_zero_budget_preserves_residual(tmp_path,monkeypatch):
    from vnvoice import recovery_policy
    monkeypatch.setattr(recovery_policy,'rank_evidence_groups',lambda *a: (_ for _ in ()).throw(AssertionError('unneeded ranking')))
    p=write(tmp_path/'x.wav',np.full(16000,1000,dtype=np.int16))
    with wave.open(str(p),'rb') as f:
        out=recover_residual(None,f,[(0,1000)],[],'zh',dict(beam_size=3,patience=1),mode='balanced',budget=DecodeBudget(0,0))
    assert out.deep_report['deferred']==1 and out.deep_report['remaining_ms']==1000


def test_independent_budget_no_model_load(tmp_path,monkeypatch):
    p=write(tmp_path/'x.wav',np.full(16000,1000,dtype=np.int16))
    monkeypatch.setattr(chinese_asr,'resolve_gap_verifier',lambda *a:('sensevoice',{'path':'fake'},''))
    monkeypatch.setattr(chinese_asr,'create_recognizer',lambda *a: (_ for _ in ()).throw(AssertionError('model loaded')))
    with wave.open(str(p),'rb') as f:
        out=independent_review(f,[(0,1000)],[],'zh','sensevoice',budget=DecodeBudget(0,0))
    assert out.independent_report['deferred']==1 and out.independent_report['calls']==0


def test_integrated_deep_budget(tmp_path,monkeypatch):
    p=write(tmp_path/'x.wav',np.full(100*16000,1000,dtype=np.int16))
    mp=tmp_path/'model'; mp.mkdir()
    monkeypatch.setattr(decoded_audio_cache,'prepare_audio',lambda src,dst,**kw: dst.write_bytes(p.read_bytes()) and {})
    monkeypatch.setattr(model_manager,'inspect_model',lambda *a:{'ready':True,'path':str(mp)})
    class Empty:
        calls=0
        def transcribe(self,x,**kw):
            self.calls+=1
            return iter([]),S(language='zh')
        def close(self,retain): pass
    m=Empty(); independent=Recognizer(event='noise')
    monkeypatch.setattr(region_asr,'_LazyRegionModel',lambda *a:m)
    monkeypatch.setattr(region_model_cache,'release',lambda:None)
    monkeypatch.setattr(chinese_asr,'resolve_gap_verifier',lambda *a:('sensevoice',{'path':'fake'},''))
    monkeypatch.setattr(chinese_asr,'create_recognizer',lambda *a:independent)
    regions=[(i*2000,i*2000+500) for i in range(50)]
    out=dr.recognize_timeline_regions.__wrapped__(p,regions,'zh','small',recovery_mode='deep',verifier='sensevoice')
    r=out.recovery_budget_report
    assert r['calls']==m.calls+independent.calls<=48
    assert r['audio_seconds']<=180
    assert r['stages']['packed']['calls']==out.packed_report['calls']
    assert r['stages']['deep']['calls']==out.deep_report['calls']
    assert r['stages']['independent']['calls']==out.independent_report['calls']
    assert out.independent_report['remaining_ms']==25000
