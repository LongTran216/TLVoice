import numpy as np
from vnvoice.video_ocr import ExactFrameCache
from vnvoice import resource_runtime as rr
from vnvoice.video_tools import Cue


def test_exact_frame_cache_is_bounded_and_distinguishes_images():
    calls=[]
    def reader(img):
        calls.append(1)
        return str(img.sum()), .99
    cache=ExactFrameCache(reader,capacity=2)
    a=np.zeros((10,10),dtype=np.uint8); b=a.copy(); b[0,0]=1
    assert cache(a)==('0',.99)
    assert cache(b)==('1',.99)
    assert cache(a.copy())==('0',.99)
    assert cache.calls==2 and cache.hits==1
    cache(np.ones_like(a)); cache(b)
    assert cache.calls==4 and len(cache.entries)==2




def test_cpu_profiles(monkeypatch):
    monkeypatch.setattr(rr.os,'cpu_count',lambda:8)
    monkeypatch.setattr(rr.os,'sched_getaffinity',lambda _:set(range(8)),raising=False)
    monkeypatch.setattr(rr, 'memory_snapshot', lambda: {'available': 8*2**30})
    monkeypatch.setattr(rr, '_worker_cpu_limit', None)
    try:
        for profile,expected in [('eco',2),('balanced',4),('performance',6)]:
            rr.set_performance_profile(profile)
            assert rr.cpu_budget()==expected
            assert rr.cpu_budget(2)<=2
    finally:
        rr.set_performance_profile('balanced')


def test_cpu_budget_under_measured_memory_pressure(monkeypatch):
    monkeypatch.setattr(rr.os,'cpu_count',lambda:8)
    monkeypatch.setattr(rr.os,'sched_getaffinity',lambda _:set(range(8)),raising=False)
    monkeypatch.setattr(rr,'_worker_cpu_limit',None)
    monkeypatch.setattr(rr,'_profile','performance')
    assert rr.cpu_budget(snapshot={'available': 8*2**30}) == 6
    assert rr.cpu_budget(snapshot={'available': 3*2**30}) == 2
    assert rr.cpu_budget(snapshot={'available': 1*2**30}) == 1
