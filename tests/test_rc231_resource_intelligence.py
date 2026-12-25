import pytest
from vnvoice import region_model_cache as c, resource_runtime as r
from vnvoice.region_asr import _LazyRegionModel

@pytest.fixture(autouse=True)
def setup(monkeypatch):
    c.release()
    monkeypatch.setattr(r, '_profile', 'balanced')
    monkeypatch.setattr(r, 'memory_snapshot', lambda: {'available': 8*2**30})
    monkeypatch.setattr(c, 'memory_snapshot', r.memory_snapshot)
    yield
    c.release()


def test_review_retains_model_then_other_task_releases(tmp_path):
    (tmp_path/'model.bin').write_bytes(b'a')
    factory=lambda *a,**k: object()
    before=c.status()
    with r.model_scope(task='recognize_cue_regions'):
        first,_=c.acquire(factory,tmp_path,2)
        lazy=_LazyRegionModel(tmp_path,2); lazy.model=first; lazy.close(retain=True)
    with r.model_scope(task='recognize_cue_regions'):
        second,hit=c.acquire(factory,tmp_path,2)
        assert hit and first is second
    assert r.resource_status()['region_model_cache']['hits']==before['hits']+1
    with r.model_scope(task='recognize_word_regions'):
        assert not c.status()['cached']


def test_eco_and_pressure(tmp_path,monkeypatch):
    (tmp_path/'model.bin').write_bytes(b'a')
    factory=lambda *a,**k: object()
    c.acquire(factory,tmp_path,2)
    monkeypatch.setattr(r,'_profile','eco')
    _,hit=c.acquire(factory,tmp_path,2)
    assert not hit and not c.status()['cached']
    monkeypatch.setattr(r,'_profile','balanced')
    c.acquire(factory,tmp_path,2)
    monkeypatch.setattr(c,'memory_snapshot',lambda:{'available':4*2**30})
    c.reclaim(); assert not c.status()['cached']


def test_mutation_during_load(tmp_path):
    p=tmp_path/'model.bin'; p.write_bytes(b'a')
    def factory(*a,**k):
        p.write_bytes(b'changed'); return object()
    with pytest.raises(RuntimeError,match='thay đổi'):
        c.acquire(factory,tmp_path,2)
    assert not c.status()['cached']


def test_failed_review_releases(tmp_path):
    (tmp_path/'model.bin').write_bytes(b'a')
    model,_=c.acquire(lambda *a,**k:object(),tmp_path,2)
    lazy=_LazyRegionModel(tmp_path,2); lazy.model=model; lazy.close()
    assert not c.status()['cached'] and lazy.model is None


def test_gui_audit_records_model_reuse(tmp_path):
    from vnvoice.gui_task_runtime import gui_task_scope
    from vnvoice.quality_center import recent
    root=tmp_path/'model'; root.mkdir(); (root/'model.bin').write_bytes(b'a')
    factory=lambda *a,**k: object()
    with gui_task_scope('review',tmp_path):
        with r.model_scope(task='recognize_cue_regions'):
            c.acquire(factory,root,2)
            c.acquire(factory,root,2)
    stats=recent(tmp_path/'projects'/'quality_reports')[0]['metrics']['region_model_cache_delta']
    assert stats['loads']==1 and stats['hits']==1 and stats['load_seconds']>=0
