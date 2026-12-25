from types import SimpleNamespace as S
from test_rc149_pipeline_recovery import make_pcm, run
from test_rc121_coverage import row
from vnvoice.inference_director import InferenceDirector

class Engine:
    def __init__(self, batches): self.batches=iter(batches); self.calls=0; self.lengths=[]
    def transcribe(self,audio,**kw):
        self.calls+=1; self.lengths.append(len(audio))
        return iter(next(self.batches)),S(language='zh')

def test_partial_gap_runs_after_original_jobs(tmp_path):
    p=make_pcm(tmp_path,60)
    m=Engine([[row(0,1,'甲')]]*2+[[row(0,1,'乙')]]*2+[[row(0,2,'丙')]]*2)
    progress=[]
    out,r=run(m,p,[],[(16000,64000),(80000,96000)],60,high_recall=True,adaptive_gaps=True,progress=lambda n,t,s:progress.append(n/t))
    # Short original job first; long original job second; its tail last.
    assert [(s.start,s.end,s.text) for s in out]==[(1,2,'乙'),(2,4,'丙'),(5,6,'甲')]
    assert r['partial_gap_followups']==1 and m.calls==6 and not r['unresolved']
    assert progress==sorted(progress) and progress[-1]==1

def test_partial_followup_bounded(tmp_path):
    p=make_pcm(tmp_path,60); pending=[]
    m=Engine([[row(0,1,'甲')]]*2+[[row(0,1,'乙')]]*2)
    out,r=run(m,p,[],[(16000,80000)],60,high_recall=True,adaptive_gaps=True,pending=pending)
    assert m.calls==4 and len(out)==2
    assert r['partial_gap_remaining']==1 and pending==[(3.,5.,[])]
    assert r['unresolved'][0]['reason']=='partial_coverage'

def test_budget_still_shared(tmp_path):
    p=make_pcm(tmp_path,60); inf=InferenceDirector(60,high_recall=True); inf.report['call_limit']=2
    m=Engine([[row(0,1,'甲')]]*2)
    out,r=run(m,p,[],[(16000,64000)],60,high_recall=True,adaptive_gaps=True,inference=inf)
    assert m.calls==2 and len(out)==1 and r['unresolved'][0]['start']==2
    assert r['unresolved'][0]['reason']=='inference_budget'

def test_long_context_padding(tmp_path):
    p=make_pcm(tmp_path,60)
    m=Engine([[],[row(.4,4.4,'甲')],[row(0,4,'甲')]])
    out,r=run(m,p,[],[(16000,80000)],60,high_recall=True,adaptive_gaps=True)
    assert m.lengths==[64000,76800,64000] and len(out)==1
