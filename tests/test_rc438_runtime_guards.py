import pytest
from vnvoice import resource_runtime as r, tts_idle

class Engine:
    def __init__(self): self._tts = object()
    @property
    def ready(self): return self._tts is not None

@pytest.fixture
def engine(monkeypatch):
    monkeypatch.setattr(r, '_profile', 'balanced')
    e = Engine()
    with r.MODEL_LOCK: tts_idle.touch(e)
    try: yield e
    finally:
        with r.MODEL_LOCK: tts_idle.release(e)

@pytest.mark.parametrize('outer', ['TTS','wrapper'])
@pytest.mark.parametrize('kind', ['external','release_tts'])
def test_nested_live_tts_guard(engine, monkeypatch, outer, kind):
    monkeypatch.setattr(r,'memory_snapshot',lambda:{'available':8*2**30})
    with r.model_scope(task=outer):
        with r.model_scope(task='TTS'):
            with pytest.raises(RuntimeError,match='TTS đang sử dụng'):
                with r.model_scope(**{kind:True}): pytest.fail('entered')
            assert engine.ready
        assert engine.ready
    assert not getattr(r._local,'tts_depth',0)

def test_generic_pressure_reclaims_idle(engine,monkeypatch):
    monkeypatch.setattr(r,'memory_snapshot',lambda:{'available':(128*2**20 if engine.ready else 6*2**30)})
    with r.model_scope(task='generic'): assert not engine.ready

def test_generic_headroom_retains_idle(engine,monkeypatch):
    monkeypatch.setattr(r,'memory_snapshot',lambda:{'available':8*2**30,'total':16*2**30})
    with r.model_scope(task='generic'): assert engine.ready

def test_tts_scope_does_not_evict_under_pressure(engine,monkeypatch):
    monkeypatch.setattr(r,'memory_snapshot',lambda:{'available':3*2**30})
    with r.model_scope(task='TTS'): assert engine.ready
