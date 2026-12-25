from collections import deque
from vnvoice.recovery_strategy_memory import StrategyDirector
from vnvoice.recovery_retry_cost import preferred_cost_index


def test_memory_only_orders_comparable_remaining_targets():
    d=StrategyDirector()
    d.observe('a','a',500,0)
    d.observe('b','b',500,500)
    items=deque([(0,2000,[(500,1000)]),(3000,4500,[(3500,3700)]),
                 (5000,8000,[(5500,6100)]),(9000,10800,[(9500,10100)])])
    routes={tuple(x[:2]):'a' if i==0 else 'b' for i,x in enumerate(items)}
    seen=[]
    def cost(x):
        seen.append(x[0]); return x[1]-x[0]
    assert d.preferred_candidate_index(items,routes,lambda g,minimum:g,cost,lambda:None)==3
    assert d.last_incomparable==2 and d.last_source=='live'
    assert 3000 not in seen
    assert len(items)==4
    # No comparable candidate: preserve head, not a high historical ratio.
    assert d.preferred_candidate_index(list(items)[:3],routes,lambda g,minimum:g,cost,lambda:None)==0
    assert d.last_source=='baseline'


def test_replayed_and_reviewed_memory_use_same_gate():
    for origin in ('replayed','reviewed'):
        d=StrategyDirector()
        for i in range(2):
            d.observe(f'a{i}','a',500,0,**{origin:True})
            d.observe(f'b{i}','b',500,500,**{origin:True})
        items=[(0,2000,[(500,1000)]),(3000,4500,[(3500,4000)])]
        routes={(0,2000):'a',(3000,4500):'b'}
        assert d.preferred_candidate_index(items,routes,lambda g,minimum:g,lambda x:x[1]-x[0],lambda:None)==1
        assert d.last_source==origin
        assert d.preferred_candidate_index(items,routes,lambda g,minimum:g,lambda x:None if x[0] else 2000,lambda:None)==0


def test_same_route_cost_does_not_probe_unrelated_context():
    items=[(0,5000,[(1000,1500)]),(6000,8000,[(6500,7000)]),(9000,10500,[(9500,10000)])]
    routes={(0,5000):'a',(6000,8000):'b',(9000,10500):'a'}
    def cost(x):
        assert x[0]!=6000
        return x[1]-x[0]
    assert preferred_cost_index(items,routes,lambda g,minimum:g,lambda x:True,lambda:None,cost)==2


def test_live_budget_prefers_larger_target_over_incomparable_history(tmp_path,monkeypatch):
    import wave
    import numpy as np
    import vnvoice.acoustic_intelligence as acoustic
    import vnvoice.recovery_policy as policy
    import vnvoice.recovery_strategy as strategy
    from test_rc894_recovery_director import run
    from test_rc356_deep_recall import Model,row
    from vnvoice.recovery_policy import DecodeBudget
    regions=[(1000,1500),(4500,5000),(8000,8800),(11500,11700)]
    p=tmp_path/'a.wav'
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE',''))
        f.writeframes(np.full(16*16000,1200,dtype='<i2').tobytes())
    monkeypatch.setattr(strategy,'materially_distinct_view',lambda *a:True)
    monkeypatch.setattr(policy,'rank_evidence_groups',lambda groups,*a:groups)
    def trial(last_end):
        routes=iter(['a','b','a','b'])
        monkeypatch.setattr(acoustic,'recovery_view',lambda x:(x.copy(),next(routes)))
        # Simulate a complete successful recognition of the selected target.
        model=Model([[],[],[],[],[],[row(.6,1.1,'first')],[row(.6,last_end,'next')]])
        result=run(p,model,regions,DecodeBudget(7,30))
        return result, model
    out,m=trial(1.4)
    assert len(m.calls)==7
    assert out.deep_report['adaptive_raw_memory_incomparable']>=1
    assert out.deep_report['raw_coverage_gain_ms']==1300
    assert [x.start_ms for x in out]==[4500,8000]
    # Recreate RC991's route-only selector for a direct A/B check.
    def old(self,items,routes,residual,context_cost,check):
        self.last_incomparable=0
        return self.preferred_index([routes.get(tuple(i[:2])) if context_cost(i) is not None else None for i in items])
    monkeypatch.setattr(StrategyDirector,'preferred_candidate_index',old)
    before,old_model=trial(.8)
    assert len(old_model.calls)==7
    assert before.deep_report['raw_coverage_gain_ms']==700
    assert [x.start_ms for x in before]==[4500,11500]
    assert abs(out.deep_report['audio_seconds']-before.deep_report['audio_seconds']-.6)<1e-8
