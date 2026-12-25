from concurrent.futures import ThreadPoolExecutor
from threading import Event, Barrier
from dataclasses import dataclass
import numpy as np
import pytest
from vnvoice import speech_evidence as cache

@dataclass(frozen=True)
class Options:
    threshold: float = .5

@pytest.fixture(autouse=True)
def reset():
    cache.clear()
    yield
    cache.clear()

def test_concurrent_identical_requests():
    entered, release = Event(), Event()
    barrier = Barrier(4)
    calls = []
    def detect(x, options, sampling_rate):
        calls.append(1); entered.set(); assert release.wait(5)
        return [{'start': 0, 'end': len(x)}]
    def run():
        barrier.wait(timeout=5)
        return cache.detect_spans(detect, np.ones(16000, np.float32), Options())
    with ThreadPoolExecutor(4) as pool:
        futures = [pool.submit(run) for _ in range(4)]
        assert entered.wait(5)
        release.set()
        results = [f.result(timeout=5) for f in futures]
    assert calls == [1]
    assert results == [[(0,16000)]]*4
    results[0].clear()
    assert results[1] == [(0,16000)]

def test_clear_during_inference():
    entered, release = Event(), Event()
    def detect(x, options, sampling_rate):
        entered.set(); assert release.wait(5); return []
    with ThreadPoolExecutor(1) as pool:
        f=pool.submit(cache.detect_spans, detect, np.ones(20,np.float32), Options())
        assert entered.wait(5); cache.clear(); release.set(); assert f.result(timeout=5)==[]
    assert not cache._cache

def test_failure_releases_flight():
    calls=[]
    def detect(x, options, sampling_rate):
        calls.append(1)
        if len(calls)==1: raise RuntimeError('failed')
        return []
    x=np.ones(20,np.float32)
    with pytest.raises(RuntimeError): cache.detect_spans(detect,x,Options())
    assert cache.detect_spans(detect,x,Options())==[]
    assert cache.detect_spans(detect,x,Options())==[]
    assert len(calls)==2

@pytest.mark.parametrize('start',[.5,True,'0'])
def test_malformed_coordinates_not_cached(start):
    def detect(x, options, sampling_rate): return [{'start':start,'end':10}]
    with pytest.raises(ValueError): cache.detect_spans(detect,np.ones(20,np.float32),Options())
    assert not cache._cache
