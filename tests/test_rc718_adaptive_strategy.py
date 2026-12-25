import wave
import numpy as np
import pytest
from vnvoice.deep_gap_recovery import recover_residual
from vnvoice.recovery_policy import DecodeBudget
from vnvoice import recovery_policy
from test_rc356_deep_recall import Model,row

@pytest.fixture
def audio(tmp_path):
    t=np.arange(160000)/16000
    x=np.where(t<3,.3*np.sin(2*np.pi*7300*t),.1*np.sin(2*np.pi*440*t))
    p=tmp_path/'sample.wav'
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes((x*32767).astype('<i2').tobytes())
    return p

def run(audio,model,budget,regions=None,mode='deep',checkpoint=None):
    with wave.open(str(audio),'rb') as f:
        return recover_residual(model,f,regions or [(1000,1500),(5000,5500)],[],'zh',{'beam_size':3,'patience':1},mode=mode,budget=budget,checkpoint=checkpoint)

def test_deep_prioritizes_in_band_under_budget(audio):
    out=run(audio,Model([[row(.6,1.1,'speech')]]),DecodeBudget(1,10))
    assert [(c.start_ms,c.end_ms) for c in out]==[(5000,5500)]
    assert out.deep_report['acoustic_ranked'] and out.deep_report['deferred']==1
    assert out.deep_report['calls']==1 and out.deep_report['remaining_ms']==500

@pytest.mark.parametrize('budget',[DecodeBudget(2,10),DecodeBudget(0,0)])
def test_no_ranking_if_all_fit_or_none_fit(audio,monkeypatch,budget):
    monkeypatch.setattr(recovery_policy,'rank_evidence_groups',lambda *a: pytest.fail('unneeded rank'))
    out=run(audio,Model([[row(.6,1.1,'a')],[row(.6,1.1,'b')]]),budget)
    assert not out.deep_report['acoustic_ranked']

def test_unaffordable_group_does_not_trigger_ranking(audio,monkeypatch):
    monkeypatch.setattr(recovery_policy,'rank_evidence_groups',lambda *a: pytest.fail('unneeded rank'))
    out=run(audio,Model([[row(.6,1.1,'b')]]),DecodeBudget(1,2),[(1000,3500),(6000,6500)])
    assert out[0].start_ms==6000 and out.deep_report['deferred']==1
    assert not out.deep_report['acoustic_ranked']
