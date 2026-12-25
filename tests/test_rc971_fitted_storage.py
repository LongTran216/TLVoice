import hashlib
import os
import pytest
from vnvoice import subtitle_dubbing as d


def paths(tmp, payload):
    checksum = hashlib.sha256(payload).hexdigest()
    a = tmp / ('a'*64+'-'+float(1.2).hex()+'-'+checksum+'.wav')
    b = tmp / ('b'*64+'-'+float(1.2).hex()+'-'+checksum+'.wav')
    t = tmp/'new.partial.wav'
    a.write_bytes(payload); t.write_bytes(payload)
    return a,b,t,checksum


def test_share_and_unlink(tmp_path):
    a,b,t,h=paths(tmp_path,b'abc'*10000)
    assert d.publish_fitted_entry(tmp_path,t,b,h)
    assert a.samefile(b)
    a.unlink()
    assert b.read_bytes()==t.read_bytes()
    assert not list(tmp_path.glob('*.link.partial'))


def test_corrupted_candidate(tmp_path):
    a,b,t,h=paths(tmp_path,b'abc')
    a.write_bytes(b'bad')
    assert not d.publish_fitted_entry(tmp_path,t,b,h)
    assert b.read_bytes()==b'abc' and not a.samefile(b)


def test_unsupported_filesystem(tmp_path,monkeypatch):
    a,b,t,h=paths(tmp_path,b'abc')
    def fail(*a,**kw): raise OSError('unsupported')
    monkeypatch.setattr(os,'link',fail)
    assert not d.publish_fitted_entry(tmp_path,t,b,h)
    assert b.read_bytes()==a.read_bytes() and not a.samefile(b)


def test_independent_replacement(tmp_path):
    a,b,t,h=paths(tmp_path,b'abc')
    assert d.publish_fitted_entry(tmp_path,t,b,h)
    replacement=tmp_path/'replacement'; replacement.write_bytes(b'new')
    os.replace(replacement,a)
    assert b.read_bytes()==b'abc' and not a.samefile(b)


def test_real_checkpoint_alias(tmp_path, monkeypatch):
    import numpy as np
    import soundfile as sf
    import shutil
    from vnvoice import service
    from vnvoice.video_tools import Cue
    if not shutil.which('ffmpeg'):
        pytest.skip('FFmpeg required')
    pcm=.2*np.sin(np.arange(48000)*.04)
    monkeypatch.setattr(service,'synthesize',lambda text,out,**kw:sf.write(out,pcm,24000))
    ref=tmp_path/'ref.wav'; sf.write(ref,np.tile(pcm,2),24000)
    cache=tmp_path/'cache'; out=tmp_path/'out.wav'; report={}
    opts=dict(target_duration_ms=3800,prosody_source=str(ref),alignment_mode='strict',checkpoint_dir=cache,timing_out=report)
    cues=[Cue(0,1600,'same'),Cue(1800,3400,'same')]
    d.render_subtitle_dubbing(cues,str(out),**opts)
    files=list((cache/'fitted').glob('*.wav'))
    assert len(files)==2 and files[0].samefile(files[1])
    assert report['fit_storage_reuses']==1
    expected=out.read_bytes()
    files[0].unlink()
    d.render_subtitle_dubbing(cues,str(out),**opts)
    assert out.read_bytes()==expected
