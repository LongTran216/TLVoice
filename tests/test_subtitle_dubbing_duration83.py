"""Prevent writing reserved memory as minutes of silent WAV tail."""
import numpy as np
import soundfile as sf
from vnvoice.video_tools import Cue
from vnvoice.subtitle_dubbing import render_subtitle_dubbing

def test_no_reserved_silent_tail(tmp_path, monkeypatch):
    import vnvoice.service
    def fake(text, output, voice=''):
        sf.write(output, np.full(24000, .1, dtype='float32'), 24000)
        return output
    monkeypatch.setattr(vnvoice.service, 'synthesize', fake)
    cues = [Cue(0, 500, 'one'), Cue(500, 1000, 'two'), Cue(1000, 1500, 'three')]
    out = render_subtitle_dubbing(cues, str(tmp_path / 'out.wav'))
    info = sf.info(out)
    assert 3.20 <= info.duration <= 3.30, info.duration

def test_keeps_last_speech_longer_than_subtitle(tmp_path, monkeypatch):
    import vnvoice.service
    def fake(text, output, voice=''):
        sf.write(output, np.full(48000, .1, dtype='float32'), 24000)
        return output
    monkeypatch.setattr(vnvoice.service, 'synthesize', fake)
    out = render_subtitle_dubbing([Cue(0, 500, 'long')], str(tmp_path / 'out.wav'))
    assert 2.20 <= sf.info(out).duration <= 2.30
