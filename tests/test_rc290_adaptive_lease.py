import os
import pytest
from vnvoice import resource_runtime as r, region_model_cache as whisper, rapid_model_cache as ocr, tts_idle
from vnvoice.model_lease_policy import idle_seconds, GIB

@pytest.mark.parametrize('available,reused,expected', [(4,True,0),(5,True,30),(7,False,45),(7,True,60),(8,False,90),(8,True,180)])
def test_policy(available,reused,expected):
    assert idle_seconds({'available':available*GIB},'balanced',reused=reused)==expected
    assert idle_seconds({'available':available*GIB},'eco',reused=reused)==0

def test_unknown_and_small_tts():
    assert idle_seconds(None,'balanced',reused=True)==0
    assert idle_seconds(None,'balanced',reused=True,tts=True)==90
    assert idle_seconds({'available':6*GIB,'total':8*GIB},'balanced',tts=True)==20

@pytest.mark.parametrize('cache',[whisper,ocr])
def test_adaptive_actual_hit_and_transition(cache,tmp_path,monkeypatch):
    mem={'available':8*GIB}; clock=[0.]; timers=[]
    class FakeTimer:
        def __init__(self,delay,fn): self.delay=delay; self.fn=fn; timers.append(self)
        def start(self): pass
        def cancel(self): pass
    monkeypatch.setattr(cache,'Timer',FakeTimer)
    monkeypatch.setattr(cache,'monotonic',lambda:clock[0])
    monkeypatch.setattr(cache,'memory_snapshot',lambda:mem)
    monkeypatch.setattr(r,'memory_snapshot',lambda:mem)
    monkeypatch.setattr(r,'_profile','balanced')
    for name in ('model.bin','det.onnx','cls.onnx','rec.onnx'):
        (tmp_path/name).write_bytes(b'fake')
    calls=[]
    def factory(*a,**k): calls.append(1); return object()
    acquire=(lambda:cache.acquire(factory,tmp_path,2)[0]) if cache is whisper else (lambda:cache.acquire(tmp_path,2,factory))
    cache.release()
    try:
        with r.model_scope(task='transcribe_video' if cache is whisper else 'preview_ocr'):
            a=acquire(); assert cache.status()['idle_ttl_seconds']==90
            clock[0]=10; assert acquire() is a
            assert cache.status()['idle_ttl_seconds']==180
            assert len(timers)==1 and len(calls)==1
        clock[0]=90.1; timers[0].fn(); assert cache.status()['cached']
        mem['available']=4*GIB
        with r.model_scope(task='TTS'):
            assert not cache.status()['cached']
        timers[-1].fn(); assert not cache.status()['cached']
    finally: cache.release()

def test_whisper_identity_detects_added_renamed_and_rewritten_files(tmp_path):
    p=tmp_path/'model.bin'; p.write_bytes(b'ab'); factory=object()
    first=whisper._identity(factory,tmp_path,2)
    old=p.stat(); p.write_bytes(b'cd'); os.utime(p,ns=(old.st_atime_ns,old.st_mtime_ns))
    second=whisper._identity(factory,tmp_path,2); assert second!=first
    p.rename(tmp_path/'other.bin'); assert whisper._identity(factory,tmp_path,2)!=second
    renamed=whisper._identity(factory,tmp_path,2); (tmp_path/'config.json').write_text('{}'); assert whisper._identity(factory,tmp_path,2)!=renamed

def test_tts_single_timer_pressure(monkeypatch):
    timers=[]; clock=[0.]; memory={'available':8*GIB}
    class E:
        _tts=object()
        @property
        def ready(self): return self._tts is not None
    class FakeTimer:
        def __init__(self,delay,fn): self.fn=fn; timers.append(self)
        def start(self): pass
        def cancel(self): pass
    monkeypatch.setattr(tts_idle,'Timer',FakeTimer)
    monkeypatch.setattr(tts_idle,'monotonic',lambda:clock[0])
    monkeypatch.setattr(r,'memory_snapshot',lambda:memory)
    monkeypatch.setattr(r,'_profile','balanced')
    e=E(); tts_idle.release()
    try:
        with r.MODEL_LOCK:
            for i in range(1001):
                clock[0]=i*.01; tts_idle.touch(e)
        assert len(timers)==1
        memory['available']=3*GIB; timers[0].fn(); assert not e.ready
        e._tts=object(); tts_idle.touch(e); timers[0].fn(); assert e.ready
    finally: tts_idle.release(e)
