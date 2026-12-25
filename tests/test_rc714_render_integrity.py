import numpy as np
import soundfile as sf
import pytest
from vnvoice import subtitle_dubbing as dub, service
from vnvoice.video_tools import Cue

@pytest.mark.parametrize('subtype', ['FLOAT','DOUBLE'])
def test_nonzero_float_tail_is_not_silence(tmp_path, subtype):
    p=tmp_path/'tail.wav'
    sf.write(p,np.array([.2,.000001]),24000,subtype=subtype)
    assert dub.measured_overflow(p,1,24000)==1

@pytest.mark.parametrize('fault', ['silent','wrong_rate','stereo','empty'])
def test_render_rejects_invalid_transformed_audio(tmp_path, monkeypatch, fault):
    def synth(text,output,voice=''):
        sf.write(output,np.full(2400,.2),24000)
        return output
    monkeypatch.setattr(service,'synthesize',synth)
    def bad_fit(source,temp,index,tempo,capacity,limit,rate,*args):
        p=temp/'bad.wav'
        data={'silent':np.zeros(2400),'wrong_rate':np.full(2400,.2),'stereo':np.full((2400,2),.2),'empty':np.array([])}[fault]
        sf.write(p,data,16000 if fault=='wrong_rate' else 24000)
        return p,tempo
    monkeypatch.setattr(dub,'fit_cached_audio',bad_fit)
    target=tmp_path/'out.wav'; target.write_bytes(b'old output')
    with pytest.raises(ValueError,match='mất tiếng|không hợp lệ|không đúng định dạng hoặc trống'):
        dub.render_subtitle_dubbing([Cue(0,500,'hello')],str(target),target_duration_ms=1000,alignment_mode='strict')
    assert target.read_bytes()==b'old output'
