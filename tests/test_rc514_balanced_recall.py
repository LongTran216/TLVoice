from vnvoice.recall_verifier import select_pending,confirm_pending
from vnvoice.unified_verification import VerificationDirector
from vnvoice.inference_director import InferenceDirector
from test_rc513_actionable_recall import row
from test_rc121_coverage import pcm
from test_rc123_recall_verifier import Verifier

def test_discovery_gets_reserved_slots():
    p=[(i,i+1,[[row(i,i+1)]]) for i in range(8)]+[(i,i+1,[]) for i in range(8,12)]
    d=VerificationDirector(60,True); r={}
    chosen,deferred=select_pending(p,[],d,r)
    assert chosen==[p[i] for i in (0,1,8,2,3,9)]
    assert r['independent_selected_discovery']==2
    assert d.report['reserved_regions']==6
    assert d.report['reserved_seconds']==6
    assert deferred==[p[i] for i in (4,5,6,7,10,11)]

def test_actual_budget_preserves_discovery(pcm):
    p=[(0,1,[[row(.1,.4)]]),(1,2,[[row(1.1,1.4)]]),(2,3,[])]
    r=dict(independent_checked=0,independent_recovered=0,recovered=0,unresolved=[dict(start=a,end=b) for a,b,_ in p])
    chosen,_=select_pending(p,[],VerificationDirector(60,True),r)
    inf=InferenceDirector(60); inf.report['call_limit']=3
    out=confirm_pending([],chosen,pcm,Verifier('你好'),r,inference=inf)
    assert len(out)==2 and r['independent_only']==1 and inf.report['calls']==3
    assert r['unresolved'][0]['reason']=='independent_only_no_verified_timecode'

def test_deep_order_unchanged():
    p=[(0,1,[]),(1,2,[[row(1,2)]])]
    assert select_pending(p,[],VerificationDirector(60,False),{})==(p,[])

def test_unused_slots_available_to_confirmation():
    p=[(i,i+1,[[row(i,i+1)]]) for i in range(7)]
    d=VerificationDirector(60,True)
    assert select_pending(p,[],d,{})==(p[:6],p[6:])

def test_long_discovery_does_not_block_shorter_regions():
    p=[(0,1,[[row(0,1)]]),(1,2,[[row(1,2)]]),(2,42,[]),(42,43,[]),(43,44,[[row(43,44)]])]
    d=VerificationDirector(60,True)
    chosen,deferred=select_pending(p,[],d,{})
    assert deferred==[p[2]] and len(chosen)==4 and d.report['reserved_seconds']==4
