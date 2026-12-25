from test_rc927_singleton_partial import prepare
from test_rc928_raw_padding import run, Model, DecodeBudget
from test_rc356_deep_recall import row


def test_positive_insufficient_budget_replans(tmp_path,monkeypatch):
    p,cp,_=prepare(tmp_path,monkeypatch)
    m=Model([[row(.4,.6,'tail')]])
    out=run(p,m,[(1000,1500)],DecodeBudget(1,1.0),cp)
    assert [(c.start_ms,c.end_ms,c.text) for c in out]==[(1000,1300,'partial'),(1300,1500,'tail')]
    assert len(m.calls)==1
    assert out.deep_report['audio_seconds']==1.0
    assert out.deep_report['residual_execution_replans']==1
    assert out.deep_report['residual_execution_cached_gain_ms']==300
    assert out.deep_report['final_uncovered_ms']==0


def test_budget_still_too_small_retains_partial(tmp_path,monkeypatch):
    p,cp,first=prepare(tmp_path,monkeypatch)
    m=Model([])
    out=run(p,m,[(1000,1500)],DecodeBudget(1,.5),cp)
    assert out==first and not m.calls
    assert out.deep_report['final_uncovered_ms']==200
    assert out.deep_report['residual_plan']['duration_by_action_ms']=={'resume_primary':200}
