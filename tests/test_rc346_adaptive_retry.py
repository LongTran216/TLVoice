import wave
from types import SimpleNamespace as S
import numpy as np
from vnvoice.gap_batch_asr import recognize_packed
from vnvoice import acoustic_intelligence
from test_rc342_acoustic_planning import write
from test_rc339_gap_packing import segment


def test_alternate_packing_preserves_edges_and_clock(tmp_path,monkeypatch):
    regions=[(i*1000,i*1000+500) for i in range(35)]
    x=np.zeros(35*16000,dtype=np.int16)
    for a,b in regions: x[(a+200)*16:(b-200)*16]=2000
    prepared=[]
    def recover(a):
        prepared.append(len(a)); return a*.5,'test'
    monkeypatch.setattr(acoustic_intelligence,'recovery_view',recover)
    class Model:
        calls=[]
        def transcribe(self,x,**kw):
            self.calls.append(len(x))
            if len(self.calls)==1: return iter([]),S(language='zh')
            return iter(segment(i*.7+.21,i*.7+.29) for i in range(35)),S(language='zh')
    m=Model(); events=[]
    with wave.open(str(write(tmp_path/'x.wav',x)),'rb') as f:
        cues=recognize_packed(m,f,regions,'zh',dict(beam_size=5,patience=1),progress=lambda a,b,c:events.append(a))
    assert len(m.calls)==2 and max(m.calls)<=25*16000
    assert len(prepared)==35
    assert [(c.start_ms,c.end_ms) for c in cues]==[(a+210,a+290) for a,b in regions]
    assert events==sorted(events) and events[-1]==70


def test_unusable_alternate_does_not_consume_pack(tmp_path,monkeypatch):
    regions=[(i*1000,i*1000+500) for i in range(35)]
    x=np.ones(35*16000,dtype=np.int16)*2000
    monkeypatch.setattr(acoustic_intelligence,'recovery_view',lambda a:(a,'unusable'))
    class Model:
        calls=0
        def transcribe(self,x,**kw):
            self.calls+=1; return iter([]),S(language='zh')
    m=Model(); events=[]
    with wave.open(str(write(tmp_path/'x.wav',x)),'rb') as f:
        assert recognize_packed(m,f,regions,'zh',dict(beam_size=5,patience=1),progress=lambda a,b,c:events.append(a))==[]
    assert m.calls==2 and events==sorted(events) and events[-1]==70
