import wave
from vnvoice.deep_gap_recovery import recover_residual
from vnvoice.recovery_policy import DecodeBudget
from test_rc356_deep_recall import Model,row
from test_rc659_strategy_dashboard import source


def run(p, model, budget, checkpoint=None):
    with wave.open(str(p),'rb') as f:
        return recover_residual(model,f,[(1000,2000)],[],'zh',{'beam_size':3,'patience':1},mode='deep',checkpoint=checkpoint,budget=budget)


def test_partial_boundary_recovery_preserves_primary(tmp_path):
    p=source(tmp_path/'a.wav')
    m=Model([[row(.6,1.,'keep')],[row(.6,1.,'wrong'),row(1.1,1.6,'tail')]])
    result=run(p,m,DecodeBudget(2,10))
    assert [c.text for c in result]==['keep','tail']
    assert result.deep_report['raw_retry_partial']==1
    assert result.deep_report['raw_retry_recovered']==1
    assert len(m.calls)==2


def test_partial_retry_reuses_cache_without_budget(tmp_path):
    p=source(tmp_path/'a.wav'); cp=tmp_path/'cp'
    m=Model([[row(.6,1.,'keep')],[row(1.1,1.6,'tail')]])
    expected=run(p,m,DecodeBudget(2,10),cp)
    m=Model([])
    assert run(p,m,DecodeBudget(0,0),cp)==expected
    assert not m.calls


def test_short_residual_does_not_spend_extra_decode(tmp_path):
    p=source(tmp_path/'a.wav'); m=Model([[row(.6,1.45,'keep')]])
    result=run(p,m,DecodeBudget(2,10))
    assert len(m.calls)==1 and result.deep_report['raw_retry_partial']==0
    assert result.deep_report['remaining_ms']==150


def test_budget_preserves_primary_and_reports_partial(tmp_path):
    p=source(tmp_path/'a.wav'); m=Model([[row(.6,1.,'keep')]])
    result=run(p,m,DecodeBudget(1,10))
    assert [c.text for c in result]==['keep']
    assert result.deep_report['raw_retry_deferred']==1
    assert result.deep_report['remaining_ms']==600


def test_boundary_retry_extracts_only_complete_confident_words(tmp_path):
    from types import SimpleNamespace as S
    p=source(tmp_path/'a.wav')
    words=[S(start=.6,end=1.,word='keep',probability=.95),S(start=1.1,end=1.6,word=' tail',probability=.95)]
    m=Model([[row(.6,1.,'keep')],[row(.6,1.6,'keep tail',words)]])
    result=run(p,m,DecodeBudget(2,10))
    assert [c.text for c in result]==['keep','tail']
    words[1].probability=.3
    m=Model([[row(.6,1.,'keep')],[row(.6,1.6,'keep tail',words)]])
    result=run(p,m,DecodeBudget(2,10))
    assert [c.text for c in result]==['keep']
