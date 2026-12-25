from vnvoice.recall_verifier import AdaptiveRecallOrder, confirm_pending
from test_rc513_actionable_recall import row
from test_rc121_coverage import pcm
from test_rc123_recall_verifier import Verifier
from vnvoice.inference_director import InferenceDirector

def windows():
    return [(i,i+1,[] if i%3==2 else [[row(i,i+1)]]) for i in range(18)]

def test_adapts_to_discovery_without_dropping_windows():
    p=windows(); report={}; order=AdaptiveRecallOrder(p,report); actual=[]
    for x in order:
        actual.append(x); order.observe(order.group(x),not x[2])
    assert actual[:3]==p[:3] and actual[3]==p[5]
    assert sorted(actual,key=lambda x:x[0])==p
    assert report['independent_adaptive_reorders']>0
    assert [x for x in actual if x[2]]==[x for x in p if x[2]]

def test_bounded_exploration():
    p=windows(); order=AdaptiveRecallOrder(p,{})
    remaining=list(p); streak=0; last=None
    for x in order:
        k=order.group(x)
        if len({order.group(y) for y in remaining})==2:
            streak=streak+1 if last==k else 1
            assert streak<=3
        remaining.remove(x); last=k
        order.observe(k,bool(x[2]))

def test_no_feedback_keeps_order():
    p=windows(); assert list(AdaptiveRecallOrder(p,{}))==p

def test_equal_feedback_keeps_original_initial_order():
    p=windows()[:6]; order=AdaptiveRecallOrder(p,{})
    actual=[]
    for x in order:
        actual.append(x); order.observe(order.group(x),True)
    assert actual[:3]==p[:3] and sorted(actual,key=lambda x:x[0])==p

def test_integration_budget_and_unverified_discovery(pcm):
    p=[(0,1,[[row(.1,.4)]]),(1,2,[]),(2,3,[[row(2.1,2.4)]])]
    r=dict(independent_checked=0,independent_recovered=0,recovered=0,unresolved=[dict(start=a,end=b) for a,b,_ in p])
    inf=InferenceDirector(60); inf.report['call_limit']=2
    out=confirm_pending([],p,pcm,Verifier('你好'),r,inference=inf,adaptive=True)
    assert len(out)==1 and inf.report['calls']==2
    assert r['independent_adaptive_outcomes']=={'confirmation':{'checked':1,'useful':1},'discovery':{'checked':1,'useful':1}}
    assert r['independent_only']==1 and r['independent_inference_deferred']==1
    assert any(x.get('reason')=='independent_only_no_verified_timecode' for x in r['unresolved'])
