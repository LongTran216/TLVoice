from vnvoice.recall_verifier import AdaptiveRecallOrder, confirm_pending
from test_rc516_adaptive_recall import windows
from test_rc121_coverage import pcm
from test_rc123_recall_verifier import Verifier
from test_rc513_actionable_recall import row


def test_measured_cost_prefers_fast_group_without_starvation():
    p=windows(); r={}; order=AdaptiveRecallOrder(p,r)
    actual=[]
    for x in order:
        actual.append(x)
        k=order.group(x)
        order.observe(k, True, 10 if k=='confirmation' else .2)
    assert sorted(actual,key=lambda x:x[0])==p
    assert actual[6][2]==[]  # after two measured discovery calls, prefer discovery
    assert r['independent_adaptive_cost']['discovery']['calls']==6
    for i in range(len(actual)-3):
        if any(x[2] for x in actual[i+4:]) and any(not x[2] for x in actual[i+4:]):
            assert len({bool(x[2]) for x in actual[i:i+4]})==2


def test_cache_observations_do_not_become_cost_samples():
    order=AdaptiveRecallOrder(windows(),{})
    order.observe('confirmation',True,None)
    order.observe('confirmation',True,float('nan'))
    assert order.stats['confirmation']['checked']==2
    assert order.cost['confirmation']['calls']==0


def test_integration_records_actual_decode_only(pcm,tmp_path):
    p=[(0,1,[[row(.1,.4)]])]
    def run():
        r=dict(independent_checked=0,independent_recovered=0,recovered=0,unresolved=[dict(start=0,end=1)])
        confirm_pending([],p,pcm,Verifier('你好'),r,adaptive=True,checkpoint=tmp_path)
        return r
    a,b=run(),run()
    assert a['independent_adaptive_cost']['confirmation']['calls']==1
    assert b['independent_adaptive_cost']['confirmation']['calls']==0
    assert b['independent_adaptive_outcomes']['confirmation']['useful']==1
