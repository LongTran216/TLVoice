import wave
import numpy as np
from types import SimpleNamespace as S
from vnvoice import gap_batch_asr as g, acoustic_intelligence
from vnvoice.recovery_policy import DecodeBudget
from test_rc342_acoustic_planning import write

OPTS=dict(beam_size=5,patience=1)
class Empty:
    def __init__(self): self.inputs=[]
    def transcribe(self,x,**kw):
        self.inputs.append(x.copy()); return iter([]), S(language='zh')

def test_retry_reuses_exact_planned_pcm(tmp_path,monkeypatch):
    path=write(tmp_path/'a.wav',np.arange(64000,dtype=np.int16))
    monkeypatch.setattr(acoustic_intelligence,'recovery_view',lambda x:(x*.5,'filtered'))
    def run(limit):
        monkeypatch.setattr(g,'PLAN_PCM_LIMIT',limit)
        m=Empty()
        with wave.open(str(path),'rb') as f:
            out=g.recognize_packed(m,f,[(0,1000),(2000,3000)],'zh',OPTS)
        return out,m.inputs
    old,a=run(0); new,b=run(32000)
    assert old==new and len(a)==len(b)==2
    for x,y in zip(a,b): np.testing.assert_array_equal(x,y)
    assert new.packed_report['alternate_pcm_hits']==1
    assert new.packed_report['alternate_pcm_bytes_avoided']==32000
    assert new.packed_report['plan_pcm_peak_bytes']==32000

def test_rank_reuses_exact_centre(tmp_path,monkeypatch):
    path=write(tmp_path/'a.wav',np.arange(41*16000,dtype=np.int16))
    def run(limit):
        monkeypatch.setattr(g,'PLAN_PCM_LIMIT',limit)
        seen=[]
        def rank(x):
            seen.append(x.copy()); return (float(np.mean(x)),)
        monkeypatch.setattr(g,'acoustic_priority',rank)
        m=Empty()
        with wave.open(str(path),'rb') as f:
            out=g.recognize_packed(m,f,[(0,20000),(21000,41000)],'zh',OPTS,retry=False,budget=DecodeBudget(1,25))
        return out,seen,m.inputs
    old,a,x=run(0); new,b,y=run(4*1024*1024)
    assert old==new and len(a)==len(b)==2 and len(x)==len(y)==1
    for u,v in zip(a,b): np.testing.assert_array_equal(u,v)
    np.testing.assert_array_equal(x[0],y[0])
    assert new.packed_report['rank_pcm_hits']==2
    assert new.packed_report['rank_pcm_bytes_avoided']==64000
