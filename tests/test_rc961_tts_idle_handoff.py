from test_rc505_loaded_inventory import fake
from vnvoice import engine, resource_runtime as r, tts_idle


def test_switch_reclaims_other_before_cold_memory_check(fake, monkeypatch):
    first, state, out = fake
    first.synthesize('first', out)
    second = engine.VieNeuEngine()
    # Simulate RAM reclaimed when the old native SDK is detached.
    monkeypatch.setattr(r, 'memory_snapshot', lambda: {
        'available': (1 if first.ready else 8)*2**30, 'total': 16*2**30})
    try:
        second.synthesize('second', out)
        assert not first.ready and second.ready and state['loads'] == 2
        second.synthesize('third', out)
        assert state['loads'] == 2
    finally:
        with r.MODEL_LOCK: tts_idle.release(second)


def test_nested_scope_does_not_evict_other_engine(fake):
    first, state, out = fake
    first.synthesize('first', out)
    second = engine.VieNeuEngine()
    try:
        with r.model_scope(task='TTS'):
            second.load()
            assert first.ready and second.ready
        second.synthesize('next', out)
        assert not first.ready and second.ready and state['loads'] == 2
    finally:
        with r.MODEL_LOCK: tts_idle.release(second)


def test_invalid_input_does_not_evict(fake):
    import pytest
    first, state, out = fake
    first.load()
    second = engine.VieNeuEngine()
    with pytest.raises(ValueError): second.synthesize(' ', out)
    assert first.ready and not second.ready and state['loads'] == 1
