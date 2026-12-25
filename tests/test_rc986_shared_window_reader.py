import threading
import wave
import numpy as np
import pytest
from vnvoice.acoustic_runtime import wav_window_reader
from test_rc985_direct_wav_pcm import make_wav


def test_windows_match_legacy_and_survive_close(tmp_path):
    p=tmp_path/'audio.wav'
    raw=np.arange(-32768,32768,dtype='<i2').tobytes()
    make_wav(p,raw)
    with wav_window_reader(p) as read, wave.open(str(p),'rb') as w:
        for a,b in [(0,1000),(500,2000),(3000,4096),(0,4096)]:
            w.setpos(a*16)
            expected=np.frombuffer(w.readframes((b-a)*16),dtype='<i2').astype(np.float32)/32768
            result=read(a,b)
            np.testing.assert_array_equal(result,expected)
            assert result.flags.owndata
        for a,b in [(-1,1),(1,1),(0,4097),(1.5,2),(True,2)]:
            assert read(a,b).size==0
    p.unlink()
    np.testing.assert_array_equal(result,expected)


def test_cancel_and_truncation(tmp_path):
    p=tmp_path/'audio.wav'; make_wav(p,bytes(32000))
    event=threading.Event()
    with wav_window_reader(p,event) as read:
        event.set()
        with pytest.raises(InterruptedError): read(0,100)
    event.clear()
    p.write_bytes(p.read_bytes()[:-30])
    with pytest.raises(ValueError):
        with wav_window_reader(p): pass
