import wave
import numpy as np
from types import SimpleNamespace as S
from vnvoice.gap_batch_asr import recognize_packed
from vnvoice.recovery_policy import DecodeBudget
from test_rc339_gap_packing import pcm, segment

OPTS=dict(beam_size=5,patience=1)
class Model:
    calls=0
    def transcribe(self,x,**kw):
        self.calls+=1
        return iter([segment(.1,.4)]), S(language='zh')

def test_budget_defers_without_retry(tmp_path):
    m=Model(); regions=[(0,20000),(21000,41000),(42000,62000)]
    # Distinct windows ensure the decode budget, not exact-content reuse, is exercised.
    path=tmp_path/'x.wav'; audio=np.full(63*16000,2000,dtype='<i2')
    for i,(a,b) in enumerate(regions): audio[a*16]=2000+i
    with wave.open(str(path),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes(audio.tobytes())
    with wave.open(str(path),'rb') as f:
        out=recognize_packed(m,f,regions,'zh',OPTS,budget=DecodeBudget(1,25))
    assert m.calls==1 and out.packed_report['deferred']==2
    assert out.packed_report['remaining_ms']>40000
    assert len(out)==1

def test_cached_decode_does_not_spend_budget(tmp_path):
    m=Model(); path=pcm(tmp_path/'x.wav',3); folder=tmp_path/'cache'
    with wave.open(str(path),'rb') as f:
        first=recognize_packed(m,f,[(0,1000)],'zh',OPTS,folder=folder)
        budget=DecodeBudget(0,0)
        second=recognize_packed(m,f,[(0,1000)],'zh',OPTS,folder=folder,budget=budget)
    assert first==second and m.calls==1 and budget.calls==0

def test_budget_no_decode_preserves_remaining(tmp_path):
    m=Model()
    with wave.open(str(pcm(tmp_path/'x.wav',3)),'rb') as f:
        out=recognize_packed(m,f,[(0,1000)],'zh',OPTS,budget=DecodeBudget(0,0))
    assert m.calls==0 and out.packed_report['remaining_ms']==1000
