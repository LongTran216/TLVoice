import wave
import numpy as np
from vnvoice.recovery_strategy_memory import StrategyDirector
from vnvoice.recovery_policy import DecodeBudget
from test_rc894_recovery_director import run
from test_rc356_deep_recall import Model,row


def test_replayed_evidence_overrides_reviewed_but_not_live():
    d=StrategyDirector()
    for i in range(2):
        d.observe(f'a{i}','a',500,500,reviewed=True)
        d.observe(f'b{i}','b',500,0,reviewed=True)
    d.observe('ra','a',500,0,replayed=True)
    d.observe('rb','b',500,500,replayed=True)
    d.observe('rb','b',500,500,replayed=True)
    assert d.preferred_index(['a','b'])==1 and d.last_source=='replayed'
    assert d.replayed.report()['b']['attempts']==1
    d.observe('live','a',500,0)
    assert d.preferred_index(['a','b'])==0 and d.last_source=='baseline'
    assert d.live.report()['a']['attempts']==1


def test_replayed_partial_comparison_does_not_mix_history():
    d=StrategyDirector()
    for i in range(2):
        d.observe(f'a{i}','a',500,0,reviewed=True)
        d.observe(f'b{i}','b',500,500,reviewed=True)
    d.observe('ra','a',500,0,replayed=True)
    assert d.preferred_index(['a','b'])==0


def test_cached_success_and_failure_route_remaining_budget(tmp_path,monkeypatch):
    import vnvoice.acoustic_intelligence as acoustic
    import vnvoice.recovery_policy as policy
    import vnvoice.recovery_strategy as strategy
    routes=iter(['speech_band','original_gain','speech_band','original_gain'])
    monkeypatch.setattr(acoustic,'recovery_view',lambda x:(x.copy(),next(routes)))
    monkeypatch.setattr(strategy,'materially_distinct_view',lambda *a:True)
    monkeypatch.setattr(policy,'rank_evidence_groups',lambda groups,*a:groups)
    p=tmp_path/'a.wav'
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE',''))
        f.writeframes(np.full(16*16000,1200,dtype='<i2').tobytes())
    cp=tmp_path/('a'*64)
    regions=[(1000,1500),(4500,5000),(8000,8500),(11500,12000)]
    first=run(p,Model([[],[],[],[row(.6,1.1,'first')]]),regions[:2],DecodeBudget(4,30),cp)
    assert first.deep_report['raw_retry_calls']==2
    m=Model([[],[],[row(.6,1.1,'next')]])
    out=run(p,m,regions,DecodeBudget(3,30),cp)
    assert len(m.calls)==3
    assert out.deep_report['replayed_raw_memory']['speech_band']['gain_ms']==0
    assert out.deep_report['replayed_raw_memory']['original_gain']['gain_ms']==500
    assert out.deep_report['adaptive_raw_replay_reorders']==1
    assert [x.start_ms for x in out]==[4500,11500]
