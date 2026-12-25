import sys
from types import SimpleNamespace
from vnvoice import resource_runtime as r, production_runtime as p


def test_resource_plan_single_sample(monkeypatch):
    calls=[]
    def sample():
        calls.append(1)
        return {'available': 1<<30}
    monkeypatch.setattr(r,'memory_snapshot',sample)
    result=r.resource_plan()
    assert result['cpu_threads']==1 and len(calls)==1
    assert result['memory_at_start']['available']==1<<30


def test_no_lazy_service_import(monkeypatch):
    monkeypatch.delitem(sys.modules,'vnvoice.service',raising=False)
    monkeypatch.setattr(r,'_profile','eco')
    assert r.reclaim_idle_tts() is False
    p.release_tts()
    assert 'vnvoice.service' not in sys.modules


def test_release_loaded_engine(monkeypatch):
    engine=SimpleNamespace(_tts=object())
    monkeypatch.setitem(sys.modules,'vnvoice.service',SimpleNamespace(engine=engine))
    p.release_tts()
    assert engine._tts is None


def test_budget_fresh_at_each_boundary(monkeypatch):
    samples=iter([{'available':8<<30},{'available':1<<30}])
    monkeypatch.setattr(r,'memory_snapshot',lambda:next(samples))
    assert r.resource_plan()['cpu_threads']>=1
    assert r.resource_plan()['cpu_threads']==1


def test_scope_signature_cached(monkeypatch):
    @r.coordinated_model
    def job(cancel=None): return 7
    monkeypatch.setattr(p,'release_tts',lambda:None)
    monkeypatch.setattr(r.inspect,'signature',lambda *_: (_ for _ in ()).throw(AssertionError('repeated introspection')))
    assert job()==7
