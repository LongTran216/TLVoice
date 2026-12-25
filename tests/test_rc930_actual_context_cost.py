from vnvoice.recovery_retry_cost import preferred_cost_index
from vnvoice.recovery_efficiency import RecoveryEfficiency


def test_cost_uses_verified_context_not_standard_length():
    items=[(0,5000,[(1000,1500)]),(6000,7400,[(6500,7100)])]
    routes={(0,5000):'band',(6000,7400):'band'}
    residual=lambda g,minimum:g
    costs={0:3000,6000:1400}
    assert preferred_cost_index(items,routes,residual,lambda x:x[0]!=0,lambda:None)==0
    assert preferred_cost_index(items,routes,residual,lambda x:True,lambda:None,lambda x:costs[x[0]])==1
    costs[6000]=None
    assert preferred_cost_index(items,routes,residual,lambda x:True,lambda:None,lambda x:costs[x[0]])==0


def test_efficiency_uses_actual_cost_without_weakening_target_gate():
    items=[(0,5000,[(1000,1500)]),(6000,7400,[(6500,7100)])]
    routes={(0,5000):'a',(6000,7400):'b'}
    e=RecoveryEfficiency(); e.observe('a',500,3000,200); e.observe('b',600,1000,300)
    residual=lambda g,minimum:g
    cost=lambda x: 3000 if x[0]==0 else 1400
    assert e.preferred_index(items,routes,residual,lambda x:x[0]!=0,lambda:None)==0
    assert e.preferred_index(items,routes,residual,lambda x:True,lambda:None,cost)==1
    assert e.preferred_index(items,routes,lambda g,minimum: g if g[0][0]==1000 else [],lambda x:True,lambda:None,cost)==0


def test_live_budget_trimmed_head_competes(tmp_path,monkeypatch):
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
    regions=[(1000,1200),(2300,2500),(3600,3800),(4900,5100),(8000,8800)]
    p=tmp_path/'a.wav'; audio=np.zeros(160000,dtype='<i2')
    for a,b in regions: audio[a*16:b*16]=1200
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes(audio.tobytes())
    m=Model([[],[],[row(.6,1.4,'next')]])
    out=run(p,m,regions,DecodeBudget(3,12.2))
    assert out.deep_report['raw_actual_cost_trimmed']>=1
    assert out.deep_report['adaptive_raw_cost_reorders']==1
    assert out.deep_report['raw_retry_calls']==1
    assert out[0].start_ms==8000
    assert out.deep_report['raw_coverage_gain_ms']==800
    assert out.deep_report['audio_seconds']<=12.2
    import vnvoice.recovery_retry_cost as cost_module
    monkeypatch.setattr(cost_module,'preferred_cost_index',lambda *args:0)
    baseline=run(p,Model([[],[],[row(.4,.6,'first')]]),regions,DecodeBudget(3,12.2))
    assert baseline.deep_report['raw_padding_admissions']==1
    assert baseline.deep_report['raw_coverage_gain_ms']==200
    assert abs(baseline.deep_report['audio_seconds']-out.deep_report['audio_seconds']-2.9)<1e-8
