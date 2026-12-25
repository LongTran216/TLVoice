import pytest
from test_rc505_loaded_inventory import fake
from vnvoice import engine, resource_runtime as r, tts_memory


def test_reload_requires_cold_memory(fake, monkeypatch):
    e, state, out = fake
    monkeypatch.setattr(engine, 'cpu_budget', lambda limit: 6)
    e.synthesize('first', out)
    original = open(out, 'rb').read()
    monkeypatch.setattr(engine, 'cpu_budget', lambda limit: 1)
    monkeypatch.setattr(r, 'memory_snapshot', lambda: {'available': 1500*2**20, 'total':16*2**30})
    with pytest.raises(tts_memory.TTSMemoryPause):
        e.synthesize('second', out)
    assert state['loads'] == 1 and state['infer'] == ['A'] and not e.ready
    assert open(out, 'rb').read() == original
    monkeypatch.setattr(r, 'memory_snapshot', lambda: {'available': 8*2**30, 'total':16*2**30})
    e.synthesize('second', out)
    assert state['loads'] == 2 and len(state['infer']) == 2


def test_cold_synthesis_uses_one_scope(fake, monkeypatch):
    from contextlib import contextmanager
    e, state, out = fake
    original = engine.model_scope
    calls = []
    @contextmanager
    def observed(*args, **kwargs):
        calls.append(kwargs.get('task'))
        with original(*args, **kwargs):
            yield
    monkeypatch.setattr(engine, 'model_scope', observed)
    e.synthesize('first', out)
    e.synthesize('second', out)
    assert calls == ['TTS', 'TTS'] and state['loads'] == 1


def test_direct_load_also_checks_cold_memory(fake, monkeypatch):
    e, state, out = fake
    monkeypatch.setattr(engine, 'cpu_budget', lambda limit: 6)
    e.load()
    monkeypatch.setattr(engine, 'cpu_budget', lambda limit: 1)
    monkeypatch.setattr(r, 'memory_snapshot', lambda: {'available': 1500*2**20, 'total':16*2**30})
    with pytest.raises(tts_memory.TTSMemoryPause): e.load()
    assert state['loads'] == 1 and not e.ready
