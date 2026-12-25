from dataclasses import dataclass
import numpy as np
import pytest
from vnvoice import speech_evidence as cache

@dataclass(frozen=True)
class Options:
    threshold: float = .5
    speech_pad_ms: int = 0

@pytest.fixture(autouse=True)
def reset():
    cache.clear()
    yield
    cache.clear()


def test_exact_reuse_and_copy():
    calls=[]
    def detect(x, options, sampling_rate):
        calls.append(1)
        return [{'start': 0, 'end': len(x)}]
    x=np.ones(20, np.float32)
    a=cache.detect_spans(detect,x,Options())
    a.clear()
    assert cache.detect_spans(detect,x.copy(),Options()) == [(0,20)]
    assert len(calls)==1
    for y,o,r in [(x,Options(.35),16000),(x,Options(.5,80),16000),(x,Options(),8000),(x[:-1],Options(),16000),(x*2,Options(),16000)]:
        cache.detect_spans(detect,y,o,r)
    assert len(calls)==6


def test_empty_cached_and_invalid_not_cached():
    calls=[]
    def empty(x, options, sampling_rate):
        calls.append(1); return []
    def invalid(x, options, sampling_rate):
        calls.append(2); return [{'start': -1,'end': 50}]
    x=np.ones(20,np.float32)
    for _ in range(2):
        assert cache.detect_spans(empty,x,Options())==[]
        assert cache.detect_spans(invalid,x,Options())==[(-1,50)]
    assert calls==[1,2,2]


def test_eviction(monkeypatch):
    monkeypatch.setattr(cache,'_MAX_ENTRIES',2)
    calls=[]
    def detect(x, options, sampling_rate):
        calls.append(1); return []
    for i in (1,2,1,3,2):
        cache.detect_spans(detect,np.full(20,i,np.float32),Options())
    assert len(calls)==4
    assert len(cache._cache)==2


def test_bypass_and_mutation(monkeypatch):
    calls=[]
    def detect(x, options, sampling_rate):
        calls.append(1); x[0]=2; return []
    for _ in range(2):
        cache.detect_spans(detect,np.ones(20,np.float32),Options())
    assert len(calls)==2 and not cache._cache
    monkeypatch.setenv('VNVOICE_DISABLE_VAD_CACHE','1')
    cache.detect_spans(detect,np.ones(20,np.float32),Options())
    assert len(calls)==3 and not cache._cache


def test_detector_identity_and_exception():
    x=np.ones(20,np.float32)
    def first(x, options, sampling_rate): return []
    def second(x, options, sampling_rate): return [{'start':1,'end':2}]
    def fail(x, options, sampling_rate): raise RuntimeError('failure')
    assert cache.detect_spans(first,x,Options())==[]
    assert cache.detect_spans(second,x,Options())==[(1,2)]
    with pytest.raises(RuntimeError): cache.detect_spans(fail,x,Options())
    assert len(cache._cache)==2
