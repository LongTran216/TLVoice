import wave
from test_rc356_deep_recall import Model, row, wav
from vnvoice.deep_gap_recovery import recover_residual
from vnvoice.recovery_policy import DecodeBudget


def test_context_cache_empty_and_budget(tmp_path):
    p=wav(tmp_path/'a.wav'); cp=tmp_path/'cache'
    def run(model,regions,mode='balanced',budget=None):
        with wave.open(str(p),'rb') as f:
            return recover_residual(model,f,regions,[],'zh',{'beam_size':3,'patience':1},mode=mode,checkpoint=cp,budget=budget)
    regions=[(1000,1500),(2000,2500)]
    first=run(Model([[]]),regions)
    second=run(Model([]),regions,budget=DecodeBudget(0,0))
    assert first==second==[] and second.deep_report['context_cache_hits']==1
    assert second.deep_report['empty_context_hits']==1 and second.deep_report['remaining']==2
    assert second.deep_report['calls']==0
    changed=Model([[row(.7,1.,'new')]])
    result=run(changed,[(1000,1500)])
    assert len(changed.calls)==1 and result[0].text=='new'
    deep=Model([[]]); run(deep,regions,mode='deep'); assert len(deep.calls)==1


def test_reproject_same_context(tmp_path):
    p=wav(tmp_path/'a.wav'); cp=tmp_path/'cache'
    def run(model,regions):
        with wave.open(str(p),'rb') as f:
            return recover_residual(model,f,regions,[],'zh',{'beam_size':3,'patience':1},mode='balanced',checkpoint=cp)
    first=run(Model([[row(.7,1.,'a'),row(1.7,2.,'b'),row(2.7,3.,'c')]]),[(1000,1500),(2000,2500),(3000,3500)])
    second=run(Model([]),[(1000,1500),(1900,2500),(3000,3500)])
    assert first==second and second.deep_report['context_cache_hits']==1


def test_cached_work_not_ranked(tmp_path, monkeypatch):
    from vnvoice import recovery_policy
    p=wav(tmp_path/'a.wav'); cp=tmp_path/'cache'
    def run(model,regions,budget):
        with wave.open(str(p),'rb') as f:
            return recover_residual(model,f,regions,[],'zh',{'beam_size':3,'patience':1},mode='balanced',checkpoint=cp,budget=budget)
    run(Model([[]]),[(1000,1500)],DecodeBudget(1,10))
    def forbidden(*args,**kw): raise AssertionError('cached work must not trigger ranking')
    monkeypatch.setattr(recovery_policy,'rank_evidence_groups',forbidden)
    out=run(Model([[]]),[(1000,1500),(5000,5500)],DecodeBudget(1,10))
    assert out.deep_report['context_cache_hits']==1 and out.deep_report['calls']==1
    assert not out.deep_report['acoustic_ranked']


def test_failed_iterator_not_cached(tmp_path):
    import pytest
    p=wav(tmp_path/'a.wav'); cp=tmp_path/'cache'
    class Broken:
        def transcribe(self,*args,**kw):
            def rows():
                yield row(.7,1.,'partial')
                raise RuntimeError('decoder failed')
            return rows(),None
    args=([(1000,1500)],[],'zh',{'beam_size':3,'patience':1})
    with wave.open(str(p),'rb') as f, pytest.raises(RuntimeError):
        recover_residual(Broken(),f,*args,mode='balanced',checkpoint=cp)
    assert not list(cp.glob('gap-context-*.json'))
    m=Model([[row(.7,1.,'complete')]])
    with wave.open(str(p),'rb') as f:
        out=recover_residual(m,f,*args,mode='balanced',checkpoint=cp)
    assert len(m.calls)==1 and out[0].text=='complete'


def test_malformed_rows_not_normalized_into_cache():
    from vnvoice.deep_gap_recovery import cacheable_context_rows
    from types import SimpleNamespace as S
    assert cacheable_context_rows([])
    assert cacheable_context_rows([row(.7,1.,'a')])
    assert not cacheable_context_rows([row(.7,1.,None)])
    assert not cacheable_context_rows([row(.7,1.,'a',[S(start=.7,end=1.,word='a')])])
