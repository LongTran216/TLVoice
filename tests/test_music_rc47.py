import threading
import numpy as np
import soundfile as sf
import pytest
from vnvoice.music_quality import inspect_audio
from vnvoice.music_long import join_audio


def test_quality(tmp_path):
    p=tmp_path/'a.wav'; sf.write(p,np.full((48000,2),.25),48000)
    result=inspect_audio(p,expected_frames=48000)
    assert result['peak_dbfs']==pytest.approx(-12.04,abs=.02)
    assert not result['warnings']
    with pytest.raises(ValueError):inspect_audio(p,expected_frames=10)


def test_clipping_and_quiet(tmp_path):
    p=tmp_path/'a.wav';a=np.zeros((48000,2));a[:100]=1;sf.write(p,a,48000)
    r=inspect_audio(p);assert r['clipped_samples']==200 and r['quiet_frame_ratio']>.99
    assert len(r['warnings'])>=2


def test_silent_preserves_output(tmp_path):
    p=tmp_path/'a.wav';sf.write(p,np.zeros((48000,2)),48000)
    dest=tmp_path/'music.wav';dest.write_bytes(b'previous')
    with pytest.raises(ValueError):join_audio([p],[1],dest,0)
    assert dest.read_bytes()==b'previous'
    assert not list(tmp_path.glob('*.partial.wav'))


def test_cancel(tmp_path):
    p=tmp_path/'a.wav';sf.write(p,np.ones((48000,2))*.1,48000)
    c=threading.Event();c.set()
    with pytest.raises(InterruptedError):inspect_audio(p,c)


def test_nonfinite(tmp_path):
    p=tmp_path/'a.wav';a=np.ones((48000,2))*.1;a[5]=np.nan;sf.write(p,a,48000,subtype='FLOAT')
    with pytest.raises(ValueError):inspect_audio(p)
