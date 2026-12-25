import wave
from types import SimpleNamespace as S
import numpy as np
import pytest
from vnvoice import gap_batch_asr as g
from vnvoice.recovery_policy import DecodeBudget
from test_rc339_gap_packing import segment
from test_rc342_acoustic_planning import write

OPTS=dict(beam_size=5,patience=1)
class Model:
    def __init__(self, empty=False): self.calls=0; self.empty=empty
    def transcribe(self,x,**kw):
        self.calls+=1
        return iter([] if self.empty else [segment(.1,.4)]),S(language='zh')

def run(tmp_path, monkeypatch, *, changed=False, language='zh', empty=False, limit=1048576, budget=2):
    monkeypatch.setattr(g,'DECODE_REUSE_LIMIT',limit)
    x=np.full(28*16000,2000,dtype=np.int16)
    if changed: x[15*16000+123]=2001
    path=write(tmp_path/'x.wav',x)
    m=Model(empty); b=DecodeBudget(budget,60)
    with wave.open(str(path),'rb') as f:
        out=g.recognize_packed(m,f,[(0,13000),(15000,28000)],language,OPTS,retry=False,budget=b)
    return out,m.calls,b.calls

def test_exact_repeat_saves_decode_and_preserves_clock(tmp_path,monkeypatch):
    baseline,calls,_=run(tmp_path,monkeypatch,limit=0)
    out,new,budget=run(tmp_path,monkeypatch,budget=1)
    assert calls==2 and new==budget==1 and out==baseline
    assert [(c.start_ms,c.end_ms) for c in out]==[(100,400),(15100,15400)]
    assert out.packed_report['exact_decode_hits']==1
    assert out.packed_report['exact_decode_audio_seconds_avoided']==13
    assert 0<out.packed_report['exact_decode_peak_bytes']<=1048576

@pytest.mark.parametrize('options',[{'changed':True},{'language':'auto'},{'limit':1}])
def test_no_reuse_without_exact_eligible_evidence(tmp_path,monkeypatch,options):
    out,calls,_=run(tmp_path,monkeypatch,**options)
    assert calls==2 and out.packed_report['exact_decode_hits']==0
