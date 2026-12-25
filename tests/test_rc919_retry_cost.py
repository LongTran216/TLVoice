from vnvoice.recovery_retry_cost import preferred_cost_index
from collections import deque


def choose(items, routes, fits=lambda x:True, residual=lambda g,minimum:g):
    return preferred_cost_index(deque(items),routes,residual,fits,lambda:None)


def test_same_route_dominance():
    items=[(0,5000,[(100,500)]),(6000,8000,[(6500,7000)]),(9000,10500,[(9500,9900)])]
    routes={(x,y):'speech_band' for x,y,_ in items}
    assert choose(items,routes)==2
    assert choose(items,routes,lambda x:x[0]!=9000)==1
    assert choose(items,routes,residual=lambda g,minimum:[] if g[0][0]==9500 else g)==1
    assert choose(items,{})==0
    assert choose(items,{(0,5000):'speech_band',(6000,8000):'original_gain'})==0


def test_no_reordering_small_savings_or_less_target():
    items=[(0,5000,[(100,600)]),(6000,9000,[(6500,7100)]),(10000,11000,[(10100,10300)])]
    routes={(x,y):'speech_band' for x,y,_ in items}
    assert choose(items,routes)==0


def test_live_integration(tmp_path,monkeypatch):
    import wave
    import numpy as np
    import vnvoice.acoustic_intelligence as acoustic
    import vnvoice.recovery_strategy as strategy
    import vnvoice.recovery_policy as policy
    from test_rc894_recovery_director import run
    from test_rc356_deep_recall import Model,row
    from vnvoice.recovery_policy import DecodeBudget
    monkeypatch.setattr(acoustic,'recovery_view',lambda x:(x.copy(),'speech_band'))
    monkeypatch.setattr(strategy,'materially_distinct_view',lambda *a:True)
    monkeypatch.setattr(policy,'rank_evidence_groups',lambda groups,*a:groups)
    p=tmp_path/'a.wav'
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE',''))
        f.writeframes(np.full(10*16000,1200,dtype='<i2').tobytes())
    regions=[(1000,1200),(2300,2500),(3600,3800),(4900,5100),(8000,8800)]
    m=Model([[],[],[row(.6,1.4,'next')]])
    out=run(p,m,regions,DecodeBudget(3,30))
    assert out.deep_report['adaptive_raw_cost_reorders']==1
    assert out.deep_report['raw_retry_calls']==1
    assert out[0].start_ms==8000
    assert len(m.calls)==3
    assert out.deep_report['adaptive_raw_cost_priority_ms']==3300
    assert out.deep_report['raw_coverage_gain_ms']==800
    import vnvoice.recovery_retry_cost as cost
    monkeypatch.setattr(cost,'preferred_cost_index',lambda *a:0)
    baseline=run(p,Model([[],[],[row(.6,.8,'first')]]),regions,DecodeBudget(3,30))
    assert baseline.deep_report['raw_coverage_gain_ms']==200
    assert abs(baseline.deep_report['audio_seconds']-out.deep_report['audio_seconds']-3.3)<1e-8
