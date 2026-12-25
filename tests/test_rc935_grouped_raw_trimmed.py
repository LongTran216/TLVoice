from test_rc928_raw_padding import run,Model,row,DecodeBudget
import wave
import numpy as np


def test_grouped_raw_trimmed_reuse(tmp_path,monkeypatch):
    import vnvoice.acoustic_intelligence as acoustic
    monkeypatch.setattr(acoustic,'recovery_view',lambda x:(x*(1+np.sin(np.arange(len(x)))),'band_gain'))
    p=tmp_path/'a.wav'; cp=tmp_path/'cp'
    x=np.zeros(64000,dtype='<i2'); x[16000:24000]=1000; x[35200:43200]=1000
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes(x.tobytes())
    first=run(p,Model([[],[row(.4,.9,'raw')]]),[(1000,1500)],DecodeBudget(2,3),cp)
    assert len(first)==1
    m=Model([])
    second=run(p,m,[(1000,1500),(2200,2700)],DecodeBudget(0,0),cp)
    assert second==first and not m.calls
    assert second.deep_report['raw_grouped_trimmed_replay_gain_ms']==500
    assert second.deep_report['final_uncovered_ms']==500
    next(cp.glob('*raw-trimmed-v1.json')).write_text('[[1000,1500]]')
    third=run(p,Model([]),[(1000,1500),(2200,2700)],DecodeBudget(0,0),cp)
    assert not third and third.deep_report['final_uncovered_ms']==1000
