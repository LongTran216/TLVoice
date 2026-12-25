import wave
import numpy as np
from test_rc922_silent_padding import run,Model,row
from vnvoice.recovery_policy import DecodeBudget


def source(p):
    x=np.zeros(64000,dtype='<i2'); x[16000:24000]=1000; x[35200:43200]=1000
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes(x.tobytes())
    return p


def test_partial_trimmed_group_replay(tmp_path,monkeypatch):
    import vnvoice.acoustic_intelligence as acoustic
    monkeypatch.setattr(acoustic,'recovery_view',lambda x:(x,'raw_fallback'))
    p=source(tmp_path/'a.wav'); cp=tmp_path/'cp'
    first=run(p,Model([[row(.4,.7,'partial')]]),[(1000,1500)],DecodeBudget(1,1.3),cp)
    assert list(cp.glob('*trimmed-partial-v1.json'))
    m=Model([])
    out=run(p,m,[(1000,1500),(2200,2700)],DecodeBudget(0,0),cp)
    assert out==first and not m.calls
    assert out.deep_report['grouped_partial_trimmed_hits']==1
    assert out.deep_report['final_uncovered_ms']==700


def test_partial_trimmed_invalid_pointer(tmp_path,monkeypatch):
    import vnvoice.acoustic_intelligence as acoustic
    monkeypatch.setattr(acoustic,'recovery_view',lambda x:(x,'raw_fallback'))
    p=source(tmp_path/'a.wav'); cp=tmp_path/'cp'
    run(p,Model([[row(.4,.7,'partial')]]),[(1000,1500)],DecodeBudget(1,1.3),cp)
    next(cp.glob('*trimmed-partial-v1.json')).write_text('[900,1900]')
    m=Model([])
    out=run(p,m,[(1000,1500),(2200,2700)],DecodeBudget(0,0),cp)
    assert not out and not m.calls and out.deep_report['final_uncovered_ms']==1000
