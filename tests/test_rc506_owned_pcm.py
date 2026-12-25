import numpy as np
import soundfile as sf
import pytest
from vnvoice import subtitle_dubbing as d, service, narration_content_cache as nc
from vnvoice.video_tools import Cue


def test_move_exact_pcm(monkeypatch,tmp_path):
    src=tmp_path/'raw.wav'; dst=tmp_path/'base.wav'
    sf.write(src,np.arange(4800,dtype=np.int16),24000)
    expected=src.read_bytes()
    monkeypatch.setattr(d,'run_audio_filter',lambda *a:pytest.fail('unnecessary copy'))
    assert d.normalize_owned_voice(src,dst,1,24000)==(4800,len(expected))
    assert not src.exists() and dst.read_bytes()==expected


def test_invalid_pcm_preserves_target(tmp_path):
    src=tmp_path/'raw.wav'; dst=tmp_path/'base.wav'; dst.write_bytes(b'old')
    sf.write(src,np.zeros(4800),24000)
    with pytest.raises(ValueError): d.normalize_owned_voice(src,dst,1,24000)
    assert src.exists() and dst.read_bytes()==b'old'


def test_nonunity_fallback(monkeypatch,tmp_path):
    src=tmp_path/'raw.wav'; dst=tmp_path/'base.wav'; sf.write(src,np.ones(4800)*.2,24000)
    calls=[]
    def filter(a,b,*args):
        calls.append(args); sf.write(b,np.ones(2400)*.2,24000)
    monkeypatch.setattr(d,'run_audio_filter',filter)
    assert d.normalize_owned_voice(src,dst,1.2,24000)==(2400,0)
    assert calls and src.exists()


def test_render_and_resume(monkeypatch,tmp_path):
    monkeypatch.setattr(nc,'local_model_profile',lambda:'A')
    monkeypatch.setattr(service,'synthesize',lambda text,out,**kw:sf.write(out,np.full(4800,.2),24000))
    stats={}; args=([Cue(0,1000,'one')],str(tmp_path/'out.wav'))
    d.render_subtitle_dubbing(*args,checkpoint_dir=tmp_path/'cache',timing_out=stats)
    assert stats['direct_pcm_moves']==1 and stats['direct_pcm_bytes_avoided']>9600
    first=(tmp_path/'out.wav').read_bytes()
    d.render_subtitle_dubbing(*args,checkpoint_dir=tmp_path/'cache',timing_out=stats)
    assert stats['direct_pcm_moves']==0 and stats['base_cache_hits']==1
    assert (tmp_path/'out.wav').read_bytes()==first


def test_cancel_before_move_preserves_files(monkeypatch,tmp_path):
    from threading import Event
    src=tmp_path/'raw.wav'; dst=tmp_path/'base.wav'; dst.write_bytes(b'old')
    sf.write(src,np.full(4800,.2),24000)
    stop=Event(); original=d.validate_voice_audio
    def validate(*args):
        frames=original(*args); stop.set(); return frames
    monkeypatch.setattr(d,'validate_voice_audio',validate)
    with pytest.raises(InterruptedError): d.normalize_owned_voice(src,dst,1,24000,stop)
    assert src.exists() and dst.read_bytes()==b'old'
