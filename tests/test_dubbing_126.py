"""Release 12.6: distinguish audio-only and video-locked dubbing."""
import numpy as np
import soundfile as sf
import pytest
from vnvoice.video_tools import Cue
from vnvoice.subtitle_dubbing import render_subtitle_dubbing

def test_audio_only_keeps_long_speech(tmp_path, monkeypatch):
    import vnvoice.service
    def fake(text, output, voice=''):
        sf.write(output, np.full(48000, .2, dtype='float32'), 24000)
    monkeypatch.setattr(vnvoice.service, 'synthesize', fake)
    output = render_subtitle_dubbing([Cue(0, 500, 'long')], str(tmp_path/'out.wav'))
    assert 2.24 <= sf.info(output).duration <= 2.26

def test_video_locked_rejects_overlong_audio(tmp_path, monkeypatch):
    import vnvoice.service
    def fake(text, output, voice=''):
        sf.write(output, np.full(48000, .2, dtype='float32'), 24000)
    monkeypatch.setattr(vnvoice.service, 'synthesize', fake)
    with pytest.raises(ValueError, match='chỉ cho phép'):
        render_subtitle_dubbing([Cue(0, 500, 'long')], str(tmp_path/'out.wav'), target_duration_ms=500)
    assert not (tmp_path/'out.wav').exists()
