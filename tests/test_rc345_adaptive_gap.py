import wave
from types import SimpleNamespace as S
import numpy as np
from vnvoice.gap_batch_asr import batches, edge_silence, separator, recognize_packed
from test_rc342_acoustic_planning import write
from test_rc339_gap_packing import segment


def test_exact_silence_edge_and_floor():
    x=np.r_[np.zeros(3200),np.ones(1600),np.zeros(3200)]
    assert edge_silence(x)==(200,200)
    assert separator(edge_silence(x),edge_silence(x))==200
    x[0]=1
    assert edge_silence(x)==(0,200)
    assert separator((0,0),(0,0))==600
    assert edge_silence(np.r_[np.zeros(15),1,np.zeros(16)])==(0,1)


def test_adaptive_pack_native_clock(tmp_path):
    regions=[(i*1000,i*1000+500) for i in range(65)]
    x=np.zeros(65*16000,dtype=np.int16)
    for a,b in regions: x[(a+200)*16:(b-200)*16]=2000
    edges={r:(200,200) for r in regions}
    assert len(list(batches(regions)))==3
    assert len(list(batches(regions,edges)))==2
    class Model:
        def __init__(self): self.calls=[]
        def transcribe(self,x,**kw):
            self.calls.append(len(x))
            n=(len(x)//16+200)//700
            return iter([segment(i*.7+.21,i*.7+.29) for i in range(n)]),S(language='zh')
    m=Model()
    with wave.open(str(write(tmp_path/'x.wav',x)),'rb') as f:
        cues=recognize_packed(m,f,regions,'zh',dict(beam_size=5,patience=1))
    assert len(m.calls)==2 and max(m.calls)<=25*16000
    assert [(c.start_ms,c.end_ms) for c in cues]==[(a+210,a+290) for a,b in regions]


def test_alternate_may_remove_silence_without_exceeding_budget(tmp_path,monkeypatch):
    from vnvoice import acoustic_intelligence
    regions=[(i*1000,i*1000+500) for i in range(35)]
    x=np.zeros(35*16000,dtype=np.int16)
    for a,b in regions: x[(a+200)*16:(b-200)*16]=2000
    monkeypatch.setattr(acoustic_intelligence,'recovery_view',lambda a:(a+.001,'test'))
    class Model:
        def __init__(self): self.calls=[]
        def transcribe(self,x,**kw):
            self.calls.append(len(x)); return iter([]),S(language='zh')
    m=Model()
    with wave.open(str(write(tmp_path/'x.wav',x)),'rb') as f:
        assert recognize_packed(m,f,regions,'zh',dict(beam_size=5,patience=1))==[]
    assert len(m.calls)==3 and max(m.calls)<=25*16000
