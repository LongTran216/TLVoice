from unittest.mock import Mock
import numpy as np
from vnvoice.recovery_policy import DecodeBudget
from test_rc894_recovery_director import run
from test_rc356_deep_recall import Model,row
from test_rc659_strategy_dashboard import source


def test_cached_raw_fallback_never_redecodes(tmp_path,monkeypatch):
    import vnvoice.acoustic_intelligence as acoustic
    p=source(tmp_path/'a.wav'); cp=tmp_path/'cache'
    monkeypatch.setattr(acoustic,'recovery_view',lambda x:(np.zeros_like(x),'unusable'))
    first=run(p,Model([[]]),[(1000,1500)],DecodeBudget(1,10),cp)
    assert first.deep_report['raw_identical_primary_skips']==1
    assert first.deep_report['raw_retry_deferred']==0
    assert first.deep_report['remaining_ms']==500
    # A newly available enhancement must not trigger the same raw decode.
    view=Mock(side_effect=AssertionError('no need to reconstruct view'))
    monkeypatch.setattr(acoustic,'recovery_view',view)
    m=Model([])
    replay=run(p,m,[(1000,1500)],DecodeBudget(2,10),cp)
    assert not m.calls and not view.called
    assert replay.deep_report['raw_identical_primary_skips']==1
    assert replay.deep_report['remaining_ms']==500
    assert replay.deep_report['raw_retry_deferred']==0
    assert replay.deep_report['raw_identical_primary_context_ms']==1700


def test_equivalent_fallback_keeps_accepted_words(tmp_path,monkeypatch):
    import vnvoice.acoustic_intelligence as acoustic
    monkeypatch.setattr(acoustic,'recovery_view',lambda x:(np.zeros_like(x),'unusable'))
    p=source(tmp_path/'a.wav'); m=Model([[row(.6,.9,'keep')]])
    out=run(p,m,[(1000,1500)],DecodeBudget(2,10))
    assert len(m.calls)==1 and [c.text for c in out]==['keep']
    assert out.deep_report['remaining_ms']==200
    assert out.deep_report['raw_retry_equivalent']==1


def test_distinct_route_still_eligible(tmp_path,monkeypatch):
    import vnvoice.acoustic_intelligence as acoustic
    import vnvoice.recovery_strategy as strategy
    monkeypatch.setattr(acoustic,'recovery_view',lambda x:(x.copy(),'speech_band'))
    monkeypatch.setattr(strategy,'materially_distinct_view',lambda *a:True)
    p=source(tmp_path/'a.wav'); m=Model([[],[row(.6,1.1,'new')]])
    out=run(p,m,[(1000,1500)],DecodeBudget(2,10))
    assert len(m.calls)==2 and out[0].text=='new'
    assert out.deep_report['raw_identical_primary_skips']==0
