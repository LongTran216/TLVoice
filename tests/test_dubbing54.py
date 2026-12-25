from pathlib import Path
import pytest
from vnvoice.video_tools import Cue
from vnvoice.subtitle_dubbing import render_subtitle_dubbing


def test_rejects_invalid_dubbing(tmp_path):
    with pytest.raises(ValueError):
        render_subtitle_dubbing([], str(tmp_path / 'a.wav'))
    with pytest.raises(ValueError):
        render_subtitle_dubbing([Cue(2000, 1000, 'x')], str(tmp_path / 'a.wav'))
    with pytest.raises(ValueError):
        render_subtitle_dubbing([Cue(0, 1000, 'x')], str(tmp_path / 'a.wav'), speed=3)


def test_subtitle_dubbing_timing(tmp_path, monkeypatch):
    import numpy as np
    import soundfile as sf
    import vnvoice.service
    def fake_synthesize(text, output, voice=''):
        sf.write(output, np.ones(2400, dtype='float32') * 0.2, 24000)
        return output
    monkeypatch.setattr(vnvoice.service, 'synthesize', fake_synthesize)
    cues = [Cue(500, 1500, 'Hello'), Cue(2000, 3000, 'World')]
    output = render_subtitle_dubbing(cues, str(tmp_path / 'dub.wav'))
    audio, rate = sf.read(output)
    assert rate == 24000
    assert abs(audio[:100]).max() == 0
    assert abs(audio[12000:13000]).max() > .1
    assert abs(audio[48000:49000]).max() > .1
    assert abs(audio[30000:35000]).max() == 0
