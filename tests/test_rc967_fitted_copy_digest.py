import hashlib
from threading import Event
import numpy as np
import soundfile as sf
import pytest
from vnvoice import subtitle_dubbing as d


def test_copy_digest_single_read(tmp_path, monkeypatch):
    src=tmp_path/'src.wav'; dst=tmp_path/'dst.wav'
    payload=b'abcd'*600000
    src.write_bytes(payload)
    import builtins
    original=builtins.open; reads=[]
    def opened(path,mode='r',*a,**kw):
        if 'r' in mode: reads.append(path)
        return original(path,mode,*a,**kw)
    monkeypatch.setattr(builtins,'open',opened)
    assert d.copy_fitted_digest(src,dst)==hashlib.sha256(payload).hexdigest()
    assert reads==[src]
    assert dst.read_bytes()==payload


def test_cancel_before_copy(tmp_path):
    e=Event(); e.set()
    with pytest.raises(InterruptedError):
        d.copy_fitted_digest(tmp_path/'missing',tmp_path/'out',e)
    assert not (tmp_path/'out').exists()


def test_checkpoint_copy_both_directions(tmp_path,monkeypatch):
    src=tmp_path/'src.wav'; sf.write(src,np.full(26400,.2),24000)
    calls=[]; original=d.copy_fitted_digest
    def copy(*args,**kw):
        calls.append(args[:2]); return original(*args,**kw)
    monkeypatch.setattr(d,'copy_fitted_digest',copy)
    monkeypatch.setattr(d,'run_audio_filter',lambda src,dst,tempo,rate,cancel=None:sf.write(dst,np.full(22000,.2),rate))
    opts=dict(checkpoint_dir=tmp_path/'cache')
    a,_=d.fit_cached_audio(src,tmp_path,0,1.2,24000,1.3,24000,**opts)
    b,_=d.fit_cached_audio(src,tmp_path,1,1.2,24000,1.3,24000,**opts)
    assert len(calls)==2 and a.read_bytes()==b.read_bytes()
    assert not list((tmp_path/'cache'/'fitted').glob('*.partial.wav'))
