from types import SimpleNamespace
from vnvoice import tts_idle, tts_memory, resource_runtime as r
from vnvoice.engine import VieNeuEngine


def test_close_once_and_clear_identity():
    calls=[]
    e=VieNeuEngine(); e._tts=SimpleNamespace(close=lambda:calls.append(1)); e._threads=4; e._loaded_inventory='A'
    with r.MODEL_LOCK:
        assert tts_idle.release(e)
        assert not tts_idle.release(e)
    assert calls==[1] and not e.ready and e._threads is None and e._loaded_inventory is None


def test_close_failure_does_not_leave_ready():
    def fail(): raise RuntimeError('close failed')
    e=VieNeuEngine(); e._tts=SimpleNamespace(close=fail)
    with r.MODEL_LOCK: assert tts_idle.release(e)
    assert not e.ready


def test_memory_pressure_calls_sdk_close(monkeypatch):
    import pytest
    calls=[]; e=VieNeuEngine(); e._tts=SimpleNamespace(close=lambda:calls.append(1))
    monkeypatch.setattr(r,'memory_snapshot',lambda:{'available':600*tts_memory.MIB})
    with r.MODEL_LOCK, pytest.raises(tts_memory.TTSMemoryPause): tts_memory.check_inference(e)
    assert calls==[1] and not e.ready


def test_benchmark_preset_warmup(sdk):
    from vnvoice.tts_benchmark import benchmark
    result=benchmark(repeats=2,warmup=True)
    assert result['preset_warmup'] and all(row['loads']==0 for row in result['runs'])
    assert len([c for c in sdk if c[0]=='infer'])==3

from test_rc373_tts_performance import sdk
