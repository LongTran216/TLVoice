import numpy as np
import pytest
import soundfile as sf
from vnvoice import subtitle_dubbing as d

@pytest.mark.parametrize('value,valid', [(0,False),(3,False),(-3,False),(4,True),(-4,True),(-32768,True),(32767,True)])
def test_pcm_threshold(tmp_path,value,valid):
    p=tmp_path/'voice.wav'; sf.write(p,np.full(24000,value,dtype=np.int16),24000,subtype='PCM_16')
    if valid: assert d.validate_voice_audio(p)==24000
    else:
        with pytest.raises(ValueError,match='mất tiếng'): d.validate_voice_audio(p)

def test_nonfinite_float_rejected(tmp_path):
    p=tmp_path/'voice.wav'; sf.write(p,np.array([.2,np.nan],dtype=np.float32),24000,subtype='FLOAT')
    with pytest.raises(ValueError,match='không hợp lệ'): d.validate_voice_audio(p)

def test_unity_no_second_fit(tmp_path,monkeypatch):
    p=tmp_path/'voice.wav'; sf.write(p,np.full(24000,100,dtype=np.int16),24000)
    def unexpected(*args,**kwargs): raise AssertionError('redundant fit')
    monkeypatch.setattr(d,'fit_measured_audio',unexpected)
    stats={}
    assert d.fit_cached_audio(p,tmp_path,0,1.,24000,1.,24000,checkpoint_dir=tmp_path,stats=stats)==(p,1.)
    assert stats=={'unity_fit_bypasses':1}

def test_tiny_zero_tail_keeps_retry(tmp_path,monkeypatch):
    p=tmp_path/'voice.wav'; sf.write(p,np.r_[np.full(24000,100,dtype=np.int16),np.zeros(10,dtype=np.int16)],24000)
    calls=[]
    def fit(*args): calls.append(args); return p,1.
    monkeypatch.setattr(d,'fit_measured_audio',fit)
    assert d.fit_cached_audio(p,tmp_path,0,1.,24000,1.,24000,checkpoint_dir=tmp_path)==(p,1.)
    assert len(calls)==1
