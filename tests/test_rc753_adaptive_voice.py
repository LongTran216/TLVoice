import numpy as np
import pytest
import soundfile as sf
from vnvoice import subtitle_dubbing as d, service, narration_content_cache as nc
from vnvoice.video_tools import Cue


def write_clip(path, truncated=False):
    from pathlib import Path
    p = Path(path)
    sf.write(p, np.full(4800, .2), 24000, subtype='PCM_16')
    if truncated:
        p.write_bytes(p.read_bytes()[:-4800])


def test_truncated_non_silent_pcm_rejected(tmp_path):
    p = tmp_path/'bad.wav'
    write_clip(p, True)
    assert sf.info(p).frames == 2400
    with pytest.raises(d.InvalidCueAudio, match='thiếu dữ liệu PCM'):
        d.validate_voice_audio(p)


def test_valid_pcm_unchanged(tmp_path):
    p = tmp_path/'good.wav'
    write_clip(p)
    assert d.validate_voice_audio(p) == 4800


def test_truncated_synthesis_retries_only_failed_cue(tmp_path, monkeypatch):
    calls = []
    def synth(text, output, **kwargs):
        calls.append(text)
        write_clip(output, text == 'bad' and calls.count('bad') == 1)
    monkeypatch.setattr(service, 'synthesize', synth)
    report = {}
    d.render_subtitle_dubbing([Cue(0,500,'good'),Cue(500,1000,'bad')], str(tmp_path/'out.wav'), timing_out=report)
    assert calls == ['good','bad','bad']
    assert report['cue_audio_recovered'] == 1


def test_truncated_checkpoint_regenerated(tmp_path, monkeypatch):
    monkeypatch.setattr(nc, 'local_model_profile', lambda: 'model')
    calls = []
    def synth(text, output, **kwargs):
        calls.append(text)
        write_clip(output)
    monkeypatch.setattr(service, 'synthesize', synth)
    cache = tmp_path/'cache'
    args = ([Cue(0,500,'one'), Cue(500,1000,'two')], str(tmp_path/'out.wav'))
    d.render_subtitle_dubbing(*args, checkpoint_dir=cache)
    p = next(cache.glob('*.wav'))
    p.write_bytes(p.read_bytes()[:-4800])
    report = {}
    d.render_subtitle_dubbing(*args, checkpoint_dir=cache, timing_out=report)
    assert len(calls) == 3
    assert report['base_cache_hits'] == 1
    assert d.validate_voice_audio(p) == 4800


def test_persistent_truncation_preserves_output(tmp_path, monkeypatch):
    monkeypatch.setattr(service, 'synthesize', lambda text,output,**kw:write_clip(output,True))
    out = tmp_path/'out.wav'; out.write_bytes(b'old')
    with pytest.raises(d.InvalidCueAudio):
        d.render_subtitle_dubbing([Cue(0,500,'bad')],str(out))
    assert out.read_bytes() == b'old'


@pytest.mark.parametrize('tempo,rate', [(1.2,24000),(1.,16000)])
def test_truncated_source_rejected_before_filter(tmp_path, monkeypatch, tempo, rate):
    p = tmp_path/'bad.wav'; target = tmp_path/'target.wav'
    write_clip(p, True); target.write_bytes(b'old')
    monkeypatch.setattr(d, 'run_audio_filter', lambda *a: pytest.fail('filter must not run'))
    with pytest.raises(d.InvalidCueAudio, match='thiếu dữ liệu PCM'):
        d.normalize_owned_voice(p, target, tempo, rate)
    assert target.read_bytes() == b'old'
