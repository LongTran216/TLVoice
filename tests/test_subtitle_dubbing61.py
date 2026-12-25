"""Regression: long synthesized lines must never be cut at subtitle end."""
import numpy as np
import soundfile as sf
from vnvoice.video_tools import Cue
from vnvoice.subtitle_dubbing import render_subtitle_dubbing


def test_long_line_preserves_tail(tmp_path, monkeypatch):
    import vnvoice.service
    def fake_synthesize(text, output, voice=''):
        sf.write(output, np.ones(48000, dtype='float32') * 0.15, 24000)
        return output
    monkeypatch.setattr(vnvoice.service, 'synthesize', fake_synthesize)
    output = render_subtitle_dubbing([Cue(500, 900, 'Long spoken line')], str(tmp_path / 'out.wav'))
    data, rate = sf.read(output)
    assert rate == 24000
    assert abs(data[24000:25000]).max() > .1  # audio remains after 0.9s end
    assert abs(data[54000:57000]).max() > .1  # full 2-second speech


def test_overlapping_lines_are_sequential(tmp_path, monkeypatch):
    import vnvoice.service
    def fake_synthesize(text, output, voice=''):
        sf.write(output, np.ones(24000, dtype='float32') * 0.1, 24000)
        return output
    monkeypatch.setattr(vnvoice.service, 'synthesize', fake_synthesize)
    cues = [Cue(0, 300, 'First'), Cue(500, 800, 'Second')]
    output = render_subtitle_dubbing(cues, str(tmp_path / 'overlap.wav'))
    data, _ = sf.read(output)
    assert 0.08 < data[15000:17000].mean() < 0.12
    assert 0.08 < data[30000:32000].mean() < 0.12
    assert len(data) >= 48000  # both lines retained, not mixed together
