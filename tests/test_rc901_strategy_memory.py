import wave
import numpy as np
from vnvoice.recovery_strategy_memory import StrategyMemory
from vnvoice.recovery_policy import DecodeBudget
from test_rc894_recovery_director import run
from test_rc356_deep_recall import Model,row


def test_memory_conservative():
    m=StrategyMemory(); m.observe('a',500,0)
    assert m.preferred_index(['a','b'])==0
    m.observe('b',500,500)
    assert m.preferred_index(['a','b'])==1
    assert m.preferred_index([None,'b'])==0
    m.observe('a',500,500); m.observe('b',500,0)
    assert m.preferred_index(['a','b'])==0


def test_adaptive_retry_budget(tmp_path,monkeypatch):
    import vnvoice.acoustic_intelligence as acoustic
    import vnvoice.recovery_policy as policy
    import vnvoice.recovery_strategy as strategy
    routes=iter(['a','b','a','b'])
    monkeypatch.setattr(acoustic,'recovery_view',lambda x:(x.copy(),next(routes)))
    monkeypatch.setattr(strategy,'materially_distinct_view',lambda *a:True)
    monkeypatch.setattr(policy,'rank_evidence_groups',lambda groups,*a:groups)
    p=tmp_path/'a.wav'
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE',''))
        f.writeframes(np.full(16*16000,1200,dtype='<i2').tobytes())
    model=Model([[],[],[],[],[],[row(.6,1.1,'first')],[row(.6,1.1,'next')]])
    out=run(p,model,[(1000,1500),(4500,5000),(8000,8500),(11500,12000)],DecodeBudget(7,30))
    assert [x.start_ms for x in out]==[4500,11500]
    assert out.deep_report['adaptive_raw_reorders']==1
    assert out.deep_report['raw_retry_calls']==3 and len(model.calls)==7
    assert out.deep_report['raw_retry_deferred']==1
    assert out.deep_report['adaptive_raw_memory']['b']['gain_ms']==1000
