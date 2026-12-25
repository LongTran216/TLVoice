import numpy as np
import pytest
from vnvoice.voice_reference_quality import _active_windows, prepare_reference
from vnvoice import preview_cache as pc

@pytest.mark.parametrize('channels',[1,2,8])
def test_active_windows_equivalence(channels):
    rng=np.random.default_rng(331)
    for step in (1,7,320,3840):
        x=rng.normal(0,.003,(step*131+3,channels)).astype('float32')
        x[:step*3]=0
        for scale in (0,.9,1,1.1):
            y=x*scale
            old=[i for i in range(0,len(y),step) if np.sqrt(np.mean(y[i:i+step]**2))>=.003]
            assert _active_windows(y,step,lambda:None)==((old[0],old[-1]) if old else (None,None))

def test_partial_tail_and_cancel():
    x=np.zeros((33,2),dtype='float32'); x[-1]=.1
    assert _active_windows(x,8,lambda:None)==(32,32)
    def cancel(): raise InterruptedError()
    with pytest.raises(InterruptedError): _active_windows(x,8,cancel)

@pytest.mark.parametrize('bad',['{"0.2": 42}', '["0.2"]', '[true]'])
def test_invalid_preview_shape(tmp_path, monkeypatch,bad):
    monkeypatch.setenv('VNVOICE_PREVIEW_CACHE',str(tmp_path/'cache'))
    monkeypatch.delenv('VNVOICE_DISABLE_PREVIEW_CACHE',raising=False)
    p=tmp_path/'media'; p.write_bytes(b'abc'); calls=[]
    @pc.persistent_preview('viewport-audio')
    def extract(*args): calls.append(1); return [.3,.4]
    assert extract(p,1)==[.3,.4]
    next((tmp_path/'cache').glob('*.json')).write_text(bad)
    assert extract(p,1)==[.3,.4]
    assert extract(p,1)==[.3,.4] and len(calls)==2

def test_real_wav_preparation(tmp_path):
    import soundfile as sf
    x=np.zeros((80003,2),np.float32); x[16000:64000]=.1
    p=tmp_path/'source.wav'; sf.write(p,x,16000,subtype='FLOAT')
    out=tmp_path/'out.wav'; r=prepare_reference(p,out)
    assert r['trim_start_ms']==880 and r['trim_end_ms']==880
    assert sf.info(out).frames==51840
