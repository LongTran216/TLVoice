from types import SimpleNamespace as S
from vnvoice.recall_verifier import select_pending,confirm_pending
from vnvoice.unified_verification import VerificationDirector
from vnvoice.inference_director import InferenceDirector
from test_rc121_coverage import pcm
from test_rc123_recall_verifier import Verifier

def row(a,b,text='你好'):
    return S(start=a,end=b,text=text,avg_logprob=-.2)

def test_actionable_priority_and_empty_retained():
    pending=[(0,1,[]),(1,2,[[row(1,2)]]),(2,3,[[row(2,3)]])]
    d=VerificationDirector(60,True); d.limit=2; r={}
    chosen,deferred=select_pending(pending,[],d,r)
    assert chosen==pending[1:2] and deferred==[pending[0],pending[2]]
    chosen,_=select_pending(pending,[],VerificationDirector(60,True),{})
    assert chosen==[pending[1],pending[2],pending[0]]

def test_invalid_views_do_not_reserve_budget():
    pending=[(0,1,[[row(.1,.4)]]),(1,2,[[row(.9,1.5)]]),(2,3,[])]
    d=VerificationDirector(60,True);r={}
    chosen,deferred=select_pending(pending,[row(0,.5)],d,r)
    assert chosen==[pending[2]] and not deferred
    assert r['independent_ineligible']==2 and d.report['reserved_regions']==1

def test_stale_view_no_decode(pcm):
    old=row(.1,.4); r=dict(independent_checked=0,independent_recovered=0,recovered=0,unresolved=[])
    class Never:
        def create_stream(self): raise AssertionError('unexpected decode')
    assert confirm_pending([old],[(0,1,[[row(.1,.4)]])],pcm,Never(),r)==[old]
    assert r['independent_stale_skipped']==1

def test_tighter_actual_budget_prioritizes_recovery(pcm):
    p=[(0,1,[]),(1,2,[[row(1.1,1.4)]])]; r=dict(independent_checked=0,independent_recovered=0,recovered=0,unresolved=[dict(start=a,end=b) for a,b,_ in p])
    chosen,_=select_pending(p,[],VerificationDirector(60,True),r)
    inf=InferenceDirector(60);inf.report['call_limit']=1
    out=confirm_pending([],chosen,pcm,Verifier('你好'),r,inference=inf)
    assert len(out)==1 and out[0].start==1.1 and inf.report['calls']==1
    assert r['unresolved']==[dict(start=0,end=1)]
