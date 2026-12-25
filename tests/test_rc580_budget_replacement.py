from vnvoice.inference_director import InferenceDirector
from vnvoice.recall_verifier import select_pending, confirm_pending
from vnvoice.unified_verification import VerificationDirector
from test_rc121_coverage import pcm
from test_rc123_recall_verifier import Verifier
from test_rc513_actionable_recall import row
import pytest

@pytest.mark.parametrize('adaptive',[False,True])
def test_denied_long_window_refunds_slot_for_short_window(pcm,adaptive):
    p=[(0,2,[]),(2,3,[[row(2.1,2.4)]])]
    d=VerificationDirector(60,True); d.limit=2
    # Reserve long discovery first to reproduce a stage already committed.
    chosen,spare=d.select('independent',p,lambda x:x[:2])
    inf=InferenceDirector(60); inf.report['audio_limit']=1.1
    r=dict(independent_checked=0,independent_recovered=0,recovered=0,unresolved=[dict(start=a,end=b) for a,b,_ in p])
    out=confirm_pending([],chosen,pcm,Verifier('你好'),r,inference=inf,adaptive=adaptive,verification=d,deferred=spare)
    assert [s.start for s in out]==[2.1]
    assert inf.report['calls']==1 and inf.report['audio_seconds']==1
    assert d.report['reserved_regions']==1 and d.report['reserved_seconds']==1
    assert r['independent_replacements']==1 and r['independent_inference_deferred']==1
    assert r['unresolved']==[dict(start=0,end=2)]

def test_exhausted_calls_do_not_churn_replacements(pcm):
    p=[(0,1,[]),(1,2,[]),(2,3,[])]
    d=VerificationDirector(60,True); d.limit=2
    chosen,spare=d.select('independent',p,lambda x:x[:2])
    inf=InferenceDirector(60); inf.report['call_limit']=0
    r=dict(independent_checked=0,independent_recovered=0,recovered=0,unresolved=[dict(start=a,end=b) for a,b,_ in p])
    assert confirm_pending([],chosen,pcm,Verifier('你好'),r,inference=inf,verification=d,deferred=spare)==[]
    assert inf.report['calls']==0 and inf.report['denied']==1
    assert d.report['reserved_regions']==0 and not r.get('independent_replacements')
    assert len(r['unresolved'])==3
