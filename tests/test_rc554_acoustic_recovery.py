import wave
import numpy as np
from types import SimpleNamespace as S
from test_rc149_pipeline_recovery import make_pcm, run
from test_rc121_coverage import Model, row
from vnvoice.inference_director import InferenceDirector


def test_acoustic_priority_preserves_quiet_inband(tmp_path):
    p=tmp_path/'triage.wav'
    x=np.zeros(16000*8,dtype='<i2')
    t=np.arange(16000)/16000
    x[16000:32000]=(4000*np.sin(2*np.pi*30*t)).astype('<i2')
    x[48000:64000]=(80*np.sin(2*np.pi*440*t)).astype('<i2')
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes(x.tobytes())
    inf=InferenceDirector(8,high_recall=True); inf.report['call_limit']=2
    out,r=run(Model(['好','好']),p,[],[(16000,32000),(48000,64000)],8,high_recall=True,adaptive_gaps=True,inference=inf)
    assert len(out)==1 and out[0].start>=3
    assert r['acoustic_triage']['deprioritized_regions']==1
    assert any(q['start']==1 and q['reason']=='inference_budget' for q in r['unresolved'])


def test_weak_initial_context_confirmation(tmp_path):
    p=make_pcm(tmp_path)
    class Engine:
        def __init__(self): self.calls=0
        def transcribe(self,audio,**kw):
            self.calls+=1
            return iter([[row(.1,.4,'弱',-1.5)],[row(.7,1.,'好')],[row(.1,.4,'好')]][self.calls-1]),S(language='zh')
    out,r=run(Engine(),p,[],[(16000,32000)],high_recall=True,adaptive_gaps=True)
    assert len(out)==1 and out[0].text=='好' and r['weak_context_retries']==1


def test_weak_context_disagreement_not_inserted(tmp_path):
    p=make_pcm(tmp_path)
    class Engine:
        def __init__(self): self.calls=0
        def transcribe(self,audio,**kw):
            self.calls+=1
            return iter([[row(.1,.4,'弱',-1.5)],[row(.7,1.,'好')],[row(.1,.4,'不')]][self.calls-1]),S(language='zh')
    out,r=run(Engine(),p,[],[(16000,32000)],high_recall=True,adaptive_gaps=True)
    assert not out and r['unresolved'][0]['reason']=='unconfirmed_candidate'
