from vnvoice.recovery_policy import DecodeBudget
from test_rc894_recovery_director import run
from test_rc659_strategy_dashboard import source
from test_rc356_deep_recall import Model,row


def test_strategy_outcomes_distinguish_new_and_reused(tmp_path):
    p=source(tmp_path/'a.wav'); cp=tmp_path/'cp'
    m=Model([[],[row(.6,1.1,'raw')]])
    first=run(p,m,[(1000,1500)],DecodeBudget(2,10),cp)
    stats=first.deep_report['strategy_outcomes']
    assert sum(v['decode_calls'] for v in stats.values())==2
    primary=next(v for k,v in stats.items() if k.startswith('primary:'))
    assert primary['no_gain_groups']==1 and primary['coverage_gain_ms']==0
    assert stats['raw_decode']['coverage_gain_ms']==500
    m=Model([])
    second=run(p,m,[(1000,1500)],DecodeBudget(0,0),cp)
    stats=second.deep_report['strategy_outcomes']
    assert not m.calls and first==second
    assert set(stats)=={'primary_cache','raw_cache'}
    assert stats['raw_cache']['coverage_gain_ms']==500
    assert sum(v['decode_calls'] for v in stats.values())==0


def test_partial_gain_is_exact(tmp_path):
    p=source(tmp_path/'a.wav')
    out=run(p,Model([[row(.6,1.05,'primary')]]),[(1000,1500)],DecodeBudget(1,10))
    stats=out.deep_report['strategy_outcomes']
    assert sum(v['coverage_gain_ms'] for v in stats.values())==450
    assert sum(v['decode_calls'] for v in stats.values())==1
    assert out.deep_report['final_uncovered_ms']==50
