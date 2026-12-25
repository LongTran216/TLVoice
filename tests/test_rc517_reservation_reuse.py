from vnvoice.recall_verifier import select_pending, confirm_pending
from vnvoice.unified_verification import VerificationDirector
from vnvoice.inference_director import InferenceDirector
from test_rc513_actionable_recall import row
from test_rc121_coverage import pcm
from test_rc123_recall_verifier import Verifier


def run(pcm, adaptive=True, call_limit=2):
    p=[(0,1,[[row(.1,.5)]]),(0,1.1,[[row(.2,.6)]]),(1,2,[[row(1.1,1.4)]])]
    d=VerificationDirector(60,True); d.limit=4
    r=dict(independent_checked=0,independent_recovered=0,recovered=0,unresolved=[dict(start=a,end=b) for a,b,_ in p])
    chosen,spare=select_pending(p,[],d,r)
    r['independent_budget_deferred']=len(spare)
    inf=InferenceDirector(60); inf.report['call_limit']=call_limit
    out=confirm_pending([],chosen,pcm,Verifier('你好'),r,inference=inf,adaptive=adaptive,verification=d,deferred=spare)
    return out,d,r,inf


def test_recycles_stale_reservation(pcm):
    out,d,r,inf=run(pcm)
    assert [s.start for s in out]==[.1,1.1]
    assert d.report['reserved_regions']==2 and d.report['reserved_seconds']==2
    assert r['independent_replacements']==1 and r['independent_budget_deferred']==0
    assert inf.report['calls']==2


def test_actual_budget_still_authoritative(pcm):
    out,d,r,inf=run(pcm,call_limit=1)
    assert len(out)==1 and inf.report['calls']==1
    assert r['independent_inference_deferred']==1


def test_nonadaptive_iterator_replacement(pcm):
    out,d,r,inf=run(pcm,adaptive=False)
    assert len(out)==2 and r['independent_replacements']==1


def test_replacement_cannot_exceed_stage_budget():
    d=VerificationDirector(60,True); d.limit=4
    d.select('independent',[(0,10),(10,20)],lambda p:p)
    d.release_independent(0,10)
    assert not d.reserve_independent_replacement(20,41)
    assert d.reserve_independent_replacement(20,40)
    assert d.report['reserved_seconds']==30
    assert d.report['reserved_regions']==2
