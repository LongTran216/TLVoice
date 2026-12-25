import wave
import numpy as np
import pytest
from vnvoice.deep_gap_recovery import recover_residual
from vnvoice.recovery_policy import DecodeBudget
from vnvoice.video_tools import Cue
from test_rc356_deep_recall import Model,row

REGIONS=[(1000,1400),(2500,2900)]

def run(tmp_path, monkeypatch, *, mode='balanced', seconds=1.0, calls=1, noise=False, first_blocked=False, results=None, checkpoint=None):
    import vnvoice.acoustic_intelligence as acoustic
    monkeypatch.setattr(acoustic,'recovery_view',lambda x:(x,'raw_fallback'))
    x=np.zeros(64000,dtype='<i2')
    for a,b in REGIONS: x[a*16:b*16]=1000
    if noise: x[:]=1000
    if first_blocked: x[400*16:700*16]=1
    path=tmp_path/'fixture.wav'
    with wave.open(str(path),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes(x.tobytes())
    model=Model([[]]*calls if results is None else results)
    progress=[]
    with wave.open(str(path),'rb') as f:
        result=recover_residual(model,f,REGIONS,[Cue(1800,1900,'locked')],'zh',{'beam_size':3,'patience':1},mode=mode,budget=DecodeBudget(calls,seconds),checkpoint=checkpoint,progress=lambda a,b,c:progress.append(a/b))
    assert progress==sorted(progress)
    return result,model

@pytest.mark.parametrize('mode',['balanced','deep'])
def test_group_salvage_native_timing_and_budget(tmp_path,monkeypatch,mode):
    out,m=run(tmp_path,monkeypatch,mode=mode,results=[[row(.3,.7,'recovered')]])
    assert [(c.start_ms,c.end_ms,c.text) for c in out]==[(1000,1400,'recovered'),(1800,1900,'locked')]
    assert len(m.calls)==1 and m.calls[0][0]==16000
    r=out.deep_report
    assert r['padding_salvage_groups']==1 and r['budget_split_groups']==1
    assert r['silent_padding_saved_ms']==600 and r['remaining_ms']==400
    assert r['deferred']==1 and r['audio_seconds']==1
    assert r['primary_padding_evidence_hits']>=2

def test_later_target_if_first_padding_contains_signal(tmp_path,monkeypatch):
    out,m=run(tmp_path,monkeypatch,first_blocked=True,results=[[row(.3,.7,'later')]])
    assert [(c.start_ms,c.end_ms,c.text) for c in out]==[(1800,1900,'locked'),(2500,2900,'later')]
    assert len(m.calls)==1 and out.deep_report['deferred']==1

@pytest.mark.parametrize('kwargs',[{'noise':True},{'calls':0},{'seconds':.9},{'mode':'fast'}])
def test_no_unsafe_admission(tmp_path,monkeypatch,kwargs):
    out,m=run(tmp_path,monkeypatch,**kwargs)
    assert not m.calls and out.deep_report['deferred']==2
    assert out.deep_report['padding_salvage_groups']==0
    assert out.deep_report['remaining_ms']==800

def test_affordable_full_group_unchanged(tmp_path,monkeypatch):
    out,m=run(tmp_path,monkeypatch,seconds=3.1,results=[[row(.6,1.,'one'),row(2.1,2.5,'two')]])
    assert len(m.calls)==1 and m.calls[0][0]==49600
    assert out.deep_report['padding_salvage_groups']==0
    assert out.deep_report['primary_padding_evidence_reads']==0
    assert out.deep_report['remaining_ms']==0

def test_empty_decode_not_coverage(tmp_path,monkeypatch):
    out,m=run(tmp_path,monkeypatch)
    assert len(m.calls)==1 and out.deep_report['remaining_ms']==800
    assert out.deep_report['coverage_gain_ms']==0
