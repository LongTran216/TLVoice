import wave
from types import SimpleNamespace as S
import numpy as np
from vnvoice import gap_batch_asr as g, acoustic_intelligence
from vnvoice.recovery_policy import DecodeBudget
from test_rc339_gap_packing import segment
from test_rc342_acoustic_planning import write

class Model:
    def __init__(self): self.calls=0
    def transcribe(self,x,**kw):
        self.calls+=1
        return iter([segment(.1,.4)]),S(language='zh')

def test_budget_prioritizes_later_pack(tmp_path,monkeypatch):
    x=np.full(41*16000,1000,dtype=np.int16); x[21*16000:]=4000
    monkeypatch.setattr(g,'acoustic_priority',lambda x:(float(np.mean(x)),))
    with wave.open(str(write(tmp_path/'x.wav',x)),'rb') as f:
        out=g.recognize_packed(Model(),f,[(0,20000),(21000,41000)],'zh',dict(beam_size=5,patience=1),budget=DecodeBudget(1,25),retry=False)
    assert out[0].start_ms==21100 and out.packed_report['ranked_packs']==2
    assert out.packed_report['remaining_ms']>=20000

def test_no_ranking_when_all_fit(tmp_path,monkeypatch):
    monkeypatch.setattr(g,'acoustic_priority',lambda x: (_ for _ in ()).throw(AssertionError('unneeded ranking')))
    with wave.open(str(write(tmp_path/'x.wav',np.full(16000,1000,dtype=np.int16))),'rb') as f:
        out=g.recognize_packed(Model(),f,[(0,1000)],'zh',dict(beam_size=5,patience=1),budget=DecodeBudget(2,10))
    assert out.packed_report['ranked_packs']==0

def test_exhausted_budget_skips_preprocessing(tmp_path,monkeypatch):
    class Empty(Model):
        def transcribe(self,x,**kw): return iter([]),S(language='zh')
    monkeypatch.setattr(acoustic_intelligence,'recovery_view',lambda x: (_ for _ in ()).throw(AssertionError('unneeded alternate')))
    with wave.open(str(write(tmp_path/'x.wav',np.full(16000,1000,dtype=np.int16))),'rb') as f:
        out=g.recognize_packed(Empty(),f,[(0,1000)],'zh',dict(beam_size=5,patience=1),budget=DecodeBudget(1,10))
    assert out.packed_report['alternate_preparation_skipped']==1 and out.packed_report['remaining_ms']==1000
