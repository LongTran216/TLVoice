import wave
import numpy as np
from types import SimpleNamespace as S
from vnvoice import gap_batch_asr as g
from vnvoice.recovery_evidence import PCMRecoveryEvidence
from test_rc339_gap_packing import pcm, segment

class Model:
    def __init__(self): self.inputs=[]
    def transcribe(self,x,**kw):
        self.inputs.append(x.copy())
        return iter([segment(.1,.4)]), S(language='zh')

OPTS=dict(beam_size=5,patience=1)

def test_exact_pcm_reuse_and_bound(tmp_path, monkeypatch):
    path=pcm(tmp_path/'a.wav',4)
    def run(limit):
        monkeypatch.setattr(g,'PLAN_PCM_LIMIT',limit)
        m=Model()
        with wave.open(str(path),'rb') as f:
            out=g.recognize_packed(m,f,[(0,500),(1000,1500),(2000,2500)],'zh',OPTS,retry=False)
        return out,m.inputs
    old, a=run(0); new,b=run(16000)
    assert old==new and len(a)==len(b)==1
    np.testing.assert_array_equal(a[0],b[0])
    assert new.packed_report['plan_pcm_peak_bytes']==16000
    assert new.packed_report['plan_pcm_hits']==1
    assert new.packed_report['plan_pcm_bytes_avoided']==16000

def test_shared_silence_skips_read(tmp_path):
    path=pcm(tmp_path/'a.wav',2)
    with wave.open(str(path),"wb") as f:
        f.setparams((1,2,16000,0,"NONE","")); f.writeframes(bytes(64000))
    with wave.open(str(path),'rb') as f:
        e=f._vnvoice_recovery_evidence=PCMRecoveryEvidence()
        e.remember(0,16000,False,32000)
        m=Model()
        out=g.recognize_packed(m,f,[(0,500)],'zh',OPTS,retry=False)
        assert f.tell()==0 and not m.inputs and not out
        assert out.packed_report['plan_silence_hits']==1
        assert e.scans==1
