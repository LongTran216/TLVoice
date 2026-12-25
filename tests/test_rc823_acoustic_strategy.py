from types import SimpleNamespace as S
import pytest
from vnvoice.deep_gap_recovery import project_row
from vnvoice.recovery_policy import DecodeBudget
from test_rc356_deep_recall import Model,row
from test_rc660_boundary_recovery import run
from test_rc659_strategy_dashboard import source

@pytest.mark.parametrize('words',[
    [S(start=.6,end=1.,word='a',probability=.9),S(start=.9,end=1.2,word='b',probability=.9)],
    [S(start=.6,end=1.,word='a',probability=.9),S(start=1.,end=1.2,word='c',probability=.9)],
    [S(start=.6,end=1.,word='a',probability=.9),S(start=1.,end=1.2,word='b',probability=float('nan'))],
    [S(start=.6,end=1.,word='a',probability=.9),S(start=1.,end=2.3,word='b',probability=.9)],
])
def test_invalid_word_evidence_even_inside_target(words):
    assert project_row(row(.6,1.2,'ab',words),0,500,1500,2.2) is None

def test_valid_word_evidence_and_no_word_segment():
    words=[S(start=.6,end=.9,word='a',probability=.9),S(start=1.,end=1.2,word='b',probability=.9)]
    assert project_row(row(.55,1.25,'ab',words),0,500,1500,2.2).text=='ab'
    assert project_row(row(.55,1.25,'ab'),0,500,1500,2.2).text=='ab'

def test_no_distinct_comparison_when_budget_exhausted(tmp_path,monkeypatch):
    from vnvoice import recovery_strategy
    def fail(*args): raise AssertionError('no budget for raw retry')
    monkeypatch.setattr(recovery_strategy,'materially_distinct_view',fail)
    m=Model([[row(.6,1.,'keep')]])
    result=run(source(tmp_path/'a.wav'),m,DecodeBudget(1,10))
    assert [c.text for c in result]==['keep']
    assert result.deep_report['raw_distinct_checks_avoided']==1
    assert result.deep_report['raw_retry_deferred']==1
    assert len(m.calls)==1

def test_raw_checkpoint_still_used_when_budget_exhausted(tmp_path):
    p=source(tmp_path/'a.wav'); cp=tmp_path/'cp'
    expected=run(p,Model([[row(.6,1.,'keep')],[row(1.1,1.6,'tail')]]),DecodeBudget(2,10),cp)
    m=Model([])
    actual=run(p,m,DecodeBudget(0,0),cp)
    assert actual==expected and not m.calls
