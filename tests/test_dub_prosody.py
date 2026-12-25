import numpy as np
import soundfile as sf
import pytest
from vnvoice.dub_prosody import match_dynamics
from vnvoice.subtitle_dubbing import render_subtitle_dubbing
from vnvoice.video_tools import Cue


def test_dynamics():
    x=np.full(24000,.1,dtype=np.float32)
    s=np.repeat([.03,.04,.05,.1,.15,.18], 3000)
    y,applied=match_dynamics(x,s)
    assert applied and len(y)==len(x) and y[-100:].mean()>y[:100].mean()
    assert np.max(y)<=.1*10**(.15)+1e-6

@pytest.mark.parametrize('s',[np.zeros(16000),np.full(16000,.1),np.full(16000,np.nan)])
def test_skip(s):
    x=np.full(24000,.1,dtype=np.float32)
    y,applied=match_dynamics(x,s)
    assert not applied and np.array_equal(y,x)


def test_dub_real_reference(tmp_path,monkeypatch):
    import vnvoice.service
    monkeypatch.setattr(vnvoice.service,'synthesize',lambda text,out,voice='':sf.write(out,np.sin(np.arange(24000)*.1)*.1,24000))
    source=tmp_path/'source.wav'; out=tmp_path/'out.wav'
    sf.write(source,np.sin(np.arange(16000)*.15)*np.linspace(.03,.2,16000),16000)
    render_subtitle_dubbing([Cue(0,1000,'Xin chào')],str(out),target_duration_ms=1000,alignment_mode='safe',prosody_source=str(source))
    assert sf.info(out).frames==24000
    y,_=sf.read(out); assert np.std(y[-4000:])>np.std(y[:4000])


def test_disabled_alignment_rejected(tmp_path):
    with pytest.raises(ValueError,match='bật căn khớp'):
        render_subtitle_dubbing([Cue(0,1000,'a')],str(tmp_path/'out.wav'),target_duration_ms=1000,alignment_mode='off',prosody_source='missing')
