import numpy as np
import soundfile as sf
import pytest
from vnvoice.subtitle_dubbing import validate_voice_audio, render_subtitle_dubbing
from vnvoice.video_tools import Cue

def test_silent_voice_rejected(tmp_path):
    p=tmp_path/'silent.wav'; sf.write(p,np.zeros(2400),24000)
    with pytest.raises(ValueError,match='mất tiếng'): validate_voice_audio(p)

def test_valid_voice(tmp_path):
    p=tmp_path/'voice.wav'; sf.write(p,np.full(2400,.2),24000)
    assert validate_voice_audio(p)==2400

def test_overlap_peak_guard(tmp_path,monkeypatch):
    import vnvoice.service
    def fake(text,output,voice=''):
        sf.write(output,np.full(24000,.8),24000)
    monkeypatch.setattr(vnvoice.service,'synthesize',fake)
    out=render_subtitle_dubbing([Cue(0,1000,'a'),Cue(100,1100,'b')],str(tmp_path/'out.wav'),target_duration_ms=1500,alignment_mode='off')
    data,_=sf.read(out)
    assert .95 < np.max(data) <= .981
    assert .45 < data[1000] < .55
