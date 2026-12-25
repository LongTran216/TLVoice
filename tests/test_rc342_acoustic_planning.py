import wave
from types import SimpleNamespace as S
import numpy as np
import pytest
from vnvoice.gap_batch_asr import recognize_packed, acoustic_priority
from test_rc339_gap_packing import segment


def write(path,x):
    with wave.open(str(path),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes(x.astype('<i2').tobytes())
    return path


class Model:
    def __init__(self): self.calls=[]
    def transcribe(self,x,**kw):
        self.calls.append((x.copy(),kw))
        n=(len(x)//16+600)//1100
        return iter([segment(i*1.1+.1,i*1.1+.4) for i in range(n)]),S(language='zh')


def test_sparse_silent_regions_repack(tmp_path):
    regions=[(i*2000,i*2000+500) for i in range(65)]
    active=[regions[i] for i in range(0,65,7)]
    x=np.zeros(130*16000,dtype=np.int16)
    for a,b in active: x[a*16:b*16]=2000
    model=Model(); events=[]
    with wave.open(str(write(tmp_path/'x.wav',x)),'rb') as f:
        cues=recognize_packed(model,f,regions,'zh',dict(beam_size=5,patience=1),progress=lambda a,b,c:events.append((a,b)))
    assert len(model.calls)==1
    assert [(c.start_ms,c.end_ms) for c in cues]==[(a+100,a+400) for a,b in active]
    assert events==sorted(events) and events[-1]==(130,130)


def test_one_lsb_not_discarded(tmp_path):
    x=np.zeros(16000,dtype=np.int16); x[1800]=1
    model=Model()
    with wave.open(str(write(tmp_path/'x.wav',x)),'rb') as f:
        cues=recognize_packed(model,f,[(0,500)],'zh',dict(beam_size=5,patience=1))
    assert len(model.calls)==1 and len(cues)==1


def test_auto_prioritizes_in_band_pack(tmp_path):
    # Two 24-second regions require separate packs. First is low-frequency noise.
    t=np.arange(24*16000)/16000
    x=np.concatenate([2000*np.sin(2*np.pi*25*t),2000*np.sin(2*np.pi*600*t)]).astype(np.int16)
    class Detector:
        def __init__(self): self.calls=[]
        def transcribe(self,x,**kw):
            self.calls.append((x.copy(),kw)); return iter([segment(.1,.4)]),S(language='zh')
    model=Detector()
    with wave.open(str(write(tmp_path/'x.wav',x)),'rb') as f:
        cues=recognize_packed(model,f,[(0,24000),(24000,48000)],'auto',dict(beam_size=5,patience=1))
    assert model.calls[0][1]['language'] is None
    assert model.calls[1][1]['language']=='zh'
    np.testing.assert_array_equal(model.calls[0][0],x[24*16000:].astype(np.float32)/32768)
    assert [c.start_ms for c in cues]==[100,24100]


def test_preflight_truncated_pcm(tmp_path):
    p=write(tmp_path/'x.wav',np.zeros(16000,dtype=np.int16)); p.write_bytes(p.read_bytes()[:-1000])
    model=Model()
    with wave.open(str(p),'rb') as f:
        with pytest.raises(ValueError,match='cắt cụt'):
            recognize_packed(model,f,[(500,1000)],'zh',dict(beam_size=5,patience=1))
    assert not model.calls
