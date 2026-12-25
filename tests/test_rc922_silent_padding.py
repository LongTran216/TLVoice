import wave
import numpy as np
from vnvoice.recovery_policy import DecodeBudget,fit_silent_padding
from test_rc894_recovery_director import run
from test_rc356_deep_recall import Model,row


def source(path,noise=False):
    x=np.zeros(48000,dtype='<i2')
    x[16000:24000]=1000
    if noise: x[6400:11200]=1; x[28800:33600]=1
    with wave.open(str(path),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes(x.tobytes())
    return path


def test_exact_padding_budget(tmp_path):
    with wave.open(str(source(tmp_path/'a.wav')),'rb') as f:
        assert fit_silent_padding(f,400,2100,(1000,1500),DecodeBudget(1,1.3))==(600,1900)
        assert fit_silent_padding(f,400,2100,(1000,1500),DecodeBudget(1,1.0)) is None
        assert fit_silent_padding(f,400,2100,(1000,1500),DecodeBudget(0,10)) is None
        assert fit_silent_padding(f,400,2100,(1000,1500),DecodeBudget(1,2)) is None


def test_nonzero_padding_never_trimmed(tmp_path):
    with wave.open(str(source(tmp_path/'a.wav',True)),'rb') as f:
        assert fit_silent_padding(f,400,2100,(1000,1500),DecodeBudget(1,1.3)) is None


def test_integration_native_time(tmp_path,monkeypatch):
    import vnvoice.acoustic_intelligence as acoustic
    monkeypatch.setattr(acoustic,'recovery_view',lambda x:(x,'raw_fallback'))
    p=source(tmp_path/'a.wav')
    m=Model([[row(.4,.9,'new')]])
    out=run(p,m,[(1000,1500)],DecodeBudget(1,1.3))
    assert len(m.calls)==1 and out[0].start_ms==1000 and out[0].end_ms==1500
    assert out.deep_report['silent_padding_admissions']==1
    assert out.deep_report['silent_padding_saved_ms']==400
    assert out.deep_report['audio_seconds']==1.3
    assert out.deep_report['remaining_ms']==0


def test_no_result_still_missing(tmp_path,monkeypatch):
    import vnvoice.acoustic_intelligence as acoustic
    monkeypatch.setattr(acoustic,'recovery_view',lambda x:(x,'raw_fallback'))
    out=run(source(tmp_path/'a.wav'),Model([[]]),[(1000,1500)],DecodeBudget(1,1.3))
    assert out.deep_report['remaining_ms']==500
