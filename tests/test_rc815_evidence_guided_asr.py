import wave
from vnvoice.deep_gap_recovery import recover_residual
from vnvoice.recovery_policy import DecodeBudget
from test_rc356_deep_recall import Model,row
from test_rc659_strategy_dashboard import source


def run(p, cp, m, budget, proposals=(), language='zh'):
    with wave.open(str(p),'rb') as f:
        return recover_residual(m,f,[(1000,2000)],proposals,language,
            {'beam_size':3,'patience':1},mode='deep',checkpoint=cp,budget=budget)


def seed(tmp_path, raw_rows):
    p=source(tmp_path/'a.wav'); cp=tmp_path/'cp'
    run(p,cp,Model([[],raw_rows]),DecodeBudget(2,10))
    primary=[f for f in cp.glob('gap-context-*.json') if not f.name.endswith('-raw-v1.json')]
    assert len(primary)==1 and len(list(cp.glob('*raw-v1.json')))==1
    primary[0].unlink()
    return p,cp


def test_raw_evidence_survives_primary_eviction(tmp_path):
    p,cp=seed(tmp_path,[row(.6,1.6,'known')]); m=Model([])
    out=run(p,cp,m,DecodeBudget(0,0))
    assert [c.text for c in out]==['known'] and not m.calls
    assert out.deep_report['remaining']==0
    assert out.deep_report['raw_cache_fallback_hits']==1
    assert out.deep_report['raw_cache_fallback_recovered']==1
    assert out.deep_report['calls']==0


def test_partial_evidence_keeps_uncovered_region(tmp_path):
    p,cp=seed(tmp_path,[row(.6,1.,'known')]); m=Model([])
    out=run(p,cp,m,DecodeBudget(0,0))
    assert [c.text for c in out]==['known'] and not m.calls
    assert out.deep_report['remaining_ms']==600


def test_no_cache_no_decode(tmp_path):
    p=source(tmp_path/'a.wav'); m=Model([])
    out=run(p,tmp_path/'cp',m,DecodeBudget(0,0))
    assert not out and not m.calls and out.deep_report['remaining_ms']==1000
    assert out.deep_report['raw_cache_fallback_hits']==0


def test_primary_keeps_priority(tmp_path):
    p,cp=seed(tmp_path,[row(.6,1.6,'old')]); m=Model([[row(.6,1.6,'new')]])
    out=run(p,cp,m,DecodeBudget(1,10))
    assert [c.text for c in out]==['new'] and len(m.calls)==1
    assert out.deep_report['raw_cache_fallback_hits']==0


def test_corrupt_cache_not_used(tmp_path):
    p,cp=seed(tmp_path,[row(.6,1.6,'old')]); m=Model([])
    next(cp.glob('*raw-v1.json')).write_text('{}')
    out=run(p,cp,m,DecodeBudget(0,0))
    assert not out and not m.calls and out.deep_report['remaining_ms']==1000


def test_empty_cache_does_not_imply_coverage(tmp_path):
    p,cp=seed(tmp_path,[]); m=Model([])
    out=run(p,cp,m,DecodeBudget(0,0))
    assert not out and not m.calls and out.deep_report['remaining_ms']==1000
    assert out.deep_report['raw_cache_fallback_hits']==1
    assert out.deep_report['raw_cache_fallback_recovered']==0


def test_insufficient_seconds_does_not_spend_available_call(tmp_path):
    p,cp=seed(tmp_path,[row(.6,1.6,'known')]); m=Model([])
    out=run(p,cp,m,DecodeBudget(1,.5))
    assert [c.text for c in out]==['known'] and not m.calls
    assert out.deep_report['calls']==0 and out.deep_report['audio_seconds']==0


def test_different_language_does_not_reuse(tmp_path):
    p,cp=seed(tmp_path,[row(.6,1.6,'known')]); m=Model([])
    out=run(p,cp,m,DecodeBudget(0,0),language='en')
    assert not out and not m.calls and out.deep_report['raw_cache_fallback_hits']==0
