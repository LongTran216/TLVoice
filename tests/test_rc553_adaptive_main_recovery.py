from test_rc149_pipeline_recovery import make_pcm, run
from test_rc121_coverage import Model, row
from vnvoice.inference_director import InferenceDirector
from types import SimpleNamespace as S


def test_demand_budget_more_complete_with_same_shared_cap(tmp_path):
    p=make_pcm(tmp_path,60)
    spans=[(i*16000,(i+1)*16000) for i in range(0,12,2)]
    old=Model(['好']*12); new=Model(['好']*12)
    a,r=run(old,p,[],spans,60,high_recall=True,inference=InferenceDirector(60,high_recall=True))
    b,s=run(new,p,[],spans,60,high_recall=True,adaptive_gaps=True,inference=InferenceDirector(60,high_recall=True))
    assert len(a)==4 and old.calls==8
    assert len(b)==6 and new.calls==12 and s['call_limit']==12
    assert not s['unresolved']


def test_context_recovers_empty_gap_with_confirmation(tmp_path):
    p=make_pcm(tmp_path)
    class Engine:
        def __init__(self):self.calls=[]
        def transcribe(self,audio,**kw):
            self.calls.append(len(audio))
            return iter([[],[row(.1,.3,'outside'),row(.7,1.,'好')],[row(.1,.4,'好')]][len(self.calls)-1]),S(language='zh')
    m=Engine()
    out,r=run(m,p,[],[(16000,32000)],high_recall=True,adaptive_gaps=True)
    assert len(out)==1 and out[0].text=='好' and abs(out[0].start-1.1)<1e-6
    assert m.calls==[16000,35200,16000] and r['context_retry_calls']==1


def test_global_remaining_is_respected(tmp_path):
    p=make_pcm(tmp_path,60); inf=InferenceDirector(60,high_recall=True)
    inf.report['calls']=11
    m=Model(['好']); pending=[]
    out,r=run(m,p,[],[(16000,32000)],60,high_recall=True,adaptive_gaps=True,inference=inf,pending=pending)
    assert not out and m.calls==1 and r['call_limit']==1 and len(pending)==1


def test_no_extra_inference_for_clear_or_unmapped_audio(tmp_path):
    p=make_pcm(tmp_path,60); m=Model([])
    old=[row(1,2)]
    out,r=run(m,p,old,[(16000,32000)],60,high_recall=True,adaptive_gaps=True)
    assert out==old and m.calls==0 and r['adaptive_budget']['gap_jobs']==0


def test_context_disagreement_does_not_insert(tmp_path):
    p=make_pcm(tmp_path)
    class Engine:
        def __init__(self):self.calls=0
        def transcribe(self,audio,**kw):
            self.calls+=1
            return iter([[],[row(.7,1.,'甲')],[row(.1,.4,'乙')]][self.calls-1]),S(language='zh')
    m=Engine(); out,r=run(m,p,[],[(16000,32000)],high_recall=True,adaptive_gaps=True)
    assert not out and r['unresolved'][0]['reason']=='unconfirmed_candidate'
