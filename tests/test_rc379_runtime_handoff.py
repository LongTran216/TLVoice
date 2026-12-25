import sys
from types import SimpleNamespace
import pytest
from vnvoice import resource_runtime as r, tts_idle

class Engine:
    def __init__(self): self._tts = object()
    @property
    def ready(self): return self._tts is not None

@pytest.fixture
def private_engine(monkeypatch):
    monkeypatch.delitem(sys.modules, 'vnvoice.service', raising=False)
    monkeypatch.setattr(r, '_profile', 'balanced')
    e = Engine()
    with r.MODEL_LOCK: tts_idle.touch(e)
    try: yield e
    finally:
        with r.MODEL_LOCK: tts_idle.release(e)


def test_external_reclaims_before_critical_admission(private_engine, monkeypatch):
    e = private_engine
    monkeypatch.setattr(r, 'memory_snapshot', lambda: {'available': 128*1024**2 if e.ready else 6*2**30})
    @r.coordinated_external_model
    def external():
        assert not e.ready
        return 42
    assert external() == 42


def test_private_engine_reclaimed_at_boundary(private_engine, monkeypatch):
    monkeypatch.setattr(r, 'memory_snapshot', lambda: {'available': 3*2**30})
    assert r.reclaim_idle_tts()
    assert not private_engine.ready


def test_no_reclaim_in_active_scope(private_engine, monkeypatch):
    monkeypatch.setattr(r, 'memory_snapshot', lambda: {'available': 3*2**30})
    with r.model_scope(task='TTS'):
        assert not r.reclaim_idle_tts()
        assert private_engine.ready


def test_warm_engine_retained_with_headroom(private_engine, monkeypatch):
    monkeypatch.setattr(r, 'memory_snapshot', lambda: {'available': 8*2**30, 'total':16*2**30})
    assert not r.reclaim_idle_tts()
    assert private_engine.ready


def test_external_no_lazy_service_import(monkeypatch):
    monkeypatch.delitem(sys.modules, 'vnvoice.service', raising=False)
    monkeypatch.setattr(r, 'memory_snapshot', lambda: None)
    assert r.coordinated_external_model(lambda: 7)() == 7
    assert 'vnvoice.service' not in sys.modules


def test_external_pressure_still_rejects(private_engine, monkeypatch):
    monkeypatch.setattr(r, 'memory_snapshot', lambda: {'available': 128*1024**2})
    @r.coordinated_external_model
    def external(): pytest.fail('must not infer')
    with pytest.raises(RuntimeError, match='512 MiB'): external()
    assert not private_engine.ready
    assert r.resource_status()['active_model_scopes'] == 0


def test_external_nested_tts_does_not_release_active_engine(private_engine, monkeypatch):
    monkeypatch.setattr(r, 'memory_snapshot', lambda: {'available': 8*2**30})
    with r.model_scope(task='TTS'):
        with pytest.raises(RuntimeError, match='TTS đang sử dụng'):
            r.coordinated_external_model(lambda: pytest.fail('must not infer'))()
        assert private_engine.ready
