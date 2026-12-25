import wave
from vnvoice.deep_gap_recovery import recover_residual
from vnvoice.asr_checkpoint import save_stage
from vnvoice.recovery_policy import DecodeBudget
from test_rc356_deep_recall import Model,row
from test_rc659_strategy_dashboard import source


def run(p,m,cp,budget):
    with wave.open(str(p),'rb') as f:
        return recover_residual(m,f,[(1000,2000)],[],'zh',{'beam_size':3,'patience':1},mode='deep',checkpoint=cp,budget=budget)


def prepare(tmp_path):
    p=source(tmp_path/'a.wav'); cp=tmp_path/'cp'
    m=Model([[row(.6,1.45,'keep')]])
    out=run(p,m,cp,DecodeBudget(2,10))
    assert len(m.calls)==1 and out.deep_report['remaining_ms']==150
    stage=next(cp.glob('gap-context-*.json')).stem
    # Context is 400..2600 ms. Inject a valid completed raw stage as would
    # exist from an earlier run with different accepted coverage.
    return p,cp,stage


def test_short_tail_cache_projects_without_decode(tmp_path):
    p,cp,stage=prepare(tmp_path)
    save_stage(cp,stage+'-raw-v1',[row(1.45,1.55,'tail')],'zh',2.2)
    m=Model([]); out=run(p,m,cp,DecodeBudget(0,0))
    assert [c.text for c in out]==['keep','tail'] and not m.calls
    assert out.deep_report['raw_short_cache_hits']==1
    assert out.deep_report['raw_short_cache_gain_ms']==100
    assert out.deep_report['raw_cache_first_ms']==100
    assert out.deep_report['final_uncovered_ms']==50


def test_short_tail_without_cache_never_decodes_again(tmp_path):
    p,cp,stage=prepare(tmp_path)
    m=Model([]); out=run(p,m,cp,DecodeBudget(4,30))
    assert not m.calls and out.deep_report['raw_short_cache_hits']==0
    assert out.deep_report['final_uncovered_ms']==150


def test_short_tail_cache_rejects_cross_boundary_text(tmp_path):
    p,cp,stage=prepare(tmp_path)
    save_stage(cp,stage+'-raw-v1',[row(1.4,1.55,'overlap')],'zh',2.2)
    m=Model([]); out=run(p,m,cp,DecodeBudget(0,0))
    assert [c.text for c in out]==['keep'] and not m.calls
    assert out.deep_report['raw_short_cache_gain_ms']==0
