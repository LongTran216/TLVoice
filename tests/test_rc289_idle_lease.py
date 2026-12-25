import pytest
from vnvoice import region_model_cache, rapid_model_cache, resource_runtime

@pytest.mark.parametrize('cache',[region_model_cache,rapid_model_cache])
def test_hot_lease_single_timer_and_expiry(cache,monkeypatch):
    cache.release(); clock=[0.]; timers=[]
    class Timer:
        def __init__(self, delay, fn): self.delay=delay; self.fn=fn; timers.append(self)
        def start(self): pass
        def cancel(self): pass
    monkeypatch.setattr(cache,'Timer',Timer)
    monkeypatch.setattr(cache,'monotonic',lambda:clock[0])
    monkeypatch.setattr(cache,'memory_snapshot',lambda:{'available':8*2**30})
    monkeypatch.setattr(resource_runtime,'_profile','balanced')
    try:
        cache._entry=('key',object(),0.)
        cache.touch()
        for i in range(1,1001):
            clock[0]=i*.08; cache.touch()
        assert len(timers)==1
        clock[0]=90.1; timers[0].fn()
        assert cache.status()['cached'] and len(timers)==2
        assert timers[1].delay==pytest.approx(80.)
        clock[0]=170.2; timers[1].fn()
        assert not cache.status()['cached']
    finally: cache.release()

@pytest.mark.parametrize('cache',[region_model_cache,rapid_model_cache])
def test_stale_callback_and_pressure(cache,monkeypatch):
    cache.release(); timers=[]
    class Timer:
        def __init__(self,delay,fn): self.fn=fn; timers.append(self)
        def start(self): pass
        def cancel(self): pass
    monkeypatch.setattr(cache,'Timer',Timer)
    monkeypatch.setattr(cache,'monotonic',lambda:0.)
    monkeypatch.setattr(cache,'memory_snapshot',lambda:{'available':2**30})
    try:
        cache._entry=('old',object(),0.); cache.touch(); cache.release()
        cache._entry=('new',object(),0.); cache.touch()
        timers[0].fn(); assert cache.status()['cached']
        timers[1].fn(); assert not cache.status()['cached']
    finally: cache.release()
