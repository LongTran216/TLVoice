import numpy as np
import soundfile as sf
import pytest
from vnvoice import subtitle_dubbing as d, service


def test_stream_matches_legacy_trim(tmp_path, monkeypatch):
    rate=24000
    x=np.r_[np.zeros(3000,dtype=np.int16),np.arange(1,8001,dtype=np.int16),np.zeros(2400,dtype=np.int16)]
    src=tmp_path/'original.wav'; sf.write(src,np.ones(rate*4)*.2,rate)
    raw=tmp_path/'fixture.wav'; trimmed=tmp_path/'legacy.wav'; sf.write(raw,x,rate)
    d.trim_digital_padding(raw,trimmed,rate)
    expected=sf.read(trimmed,dtype='int16')[0]
    monkeypatch.setattr(service,'synthesize',lambda text,out,**kw:sf.write(out,x,rate))
    monkeypatch.setattr(d,'run_audio_filter',lambda *a:pytest.fail('redundant copy'))
    result,status=d.retry_fragmented_speech('Xin chào, chúng ta đi thôi!','',src,tmp_path,0,1,rate)
    assert status=='shorter'
    np.testing.assert_array_equal(sf.read(result,dtype='int16')[0],np.r_[expected,np.zeros(1920,dtype=np.int16),expected])
    assert not list(tmp_path.glob('*_clause*_raw.wav'))
    assert not list(tmp_path.glob('*_clause*_trim.wav'))


def test_clause_cancel_after_synthesis(tmp_path,monkeypatch):
    from threading import Event
    stop=Event(); src=tmp_path/'original.wav'; sf.write(src,np.ones(96000)*.2,24000); old=src.read_bytes()
    def synth(text,out,**kw):
        sf.write(out,np.ones(8000)*.2,24000); stop.set()
    monkeypatch.setattr(service,'synthesize',synth)
    with pytest.raises(InterruptedError):
        d.retry_fragmented_speech('Xin chào, chúng ta đi thôi!','',src,tmp_path,0,1,24000,stop)
    assert src.read_bytes()==old


def test_bounds_multiblock(tmp_path):
    rate=24000; p=tmp_path/'long.wav'; x=np.zeros(rate*12,dtype=np.int16); x[rate*6]=1; x[rate*7]=-1; sf.write(p,x,rate)
    with sf.SoundFile(p) as f:
        assert d.digital_padding_bounds(f,rate)==(rate*6-960,rate*7+1+960)
