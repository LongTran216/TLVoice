import threading
import wave
from concurrent.futures import ThreadPoolExecutor
import pytest
from vnvoice import resource_runtime as r


def test_foreground_preview_and_nested(monkeypatch):
    monkeypatch.setattr(r,'cpu_budget',lambda limit=8:limit)
    monkeypatch.setattr(r,'memory_snapshot',lambda:None)
    before=r.resource_status()
    assert r.background_cpu_budget()==2
    with r.model_scope():
        assert r.background_cpu_budget()==1
        with r.model_scope():
            assert r.resource_status()['active_model_scopes']==1
    after=r.resource_status()
    assert after['admissions']==before['admissions']+1
    assert after['active_model_scopes']==0
    assert r.background_cpu_budget()==2


def test_pressure_reject_and_unlock(monkeypatch):
    monkeypatch.setattr(r,'memory_snapshot',lambda:{'available':128*1024**2})
    before=r.resource_status()['pressure_rejections']
    with pytest.raises(RuntimeError,match='512 MiB'):
        with r.model_scope(): pytest.fail('admitted')
    assert r.resource_status()['pressure_rejections']==before+1
    assert r.resource_status()['active_model_scopes']==0
    monkeypatch.setattr(r,'memory_snapshot',lambda:None)
    with r.model_scope(): pass


def test_nested_explicit_tts_release(monkeypatch):
    from vnvoice import production_runtime
    calls=[]
    monkeypatch.setattr(r,'memory_snapshot',lambda:None)
    monkeypatch.setattr(production_runtime,'release_tts',lambda:calls.append(1))
    with r.model_scope():
        with r.model_scope(release_tts=True): pass
    assert calls==[1]


def test_pcm_single_flight(tmp_path,monkeypatch):
    from vnvoice import asr_runtime,runtime_diagnostics
    from vnvoice.decoded_audio_cache import prepare_audio
    source=tmp_path/'src'; source.write_bytes(b'media')
    exe=tmp_path/'ffmpeg'; exe.write_bytes(b'exe')
    monkeypatch.setattr(runtime_diagnostics,'require_executable',lambda _:str(exe))
    entered=threading.Event(); finish=threading.Event(); calls=[]
    def decode(src,target,cancel=None):
        calls.append(1); entered.set(); assert finish.wait(5)
        with wave.open(str(target),'wb') as f:
            f.setparams((1,2,16000,0,'NONE','')); f.writeframes(bytes(32000))
        return {'recovered':False,'duration_seconds':1}
    monkeypatch.setattr(asr_runtime,'extract_audio',decode)
    with ThreadPoolExecutor(2) as pool:
        first=pool.submit(prepare_audio,source,tmp_path/'a.wav',checkpoint_dir=tmp_path/'cache')
        assert entered.wait(3)
        second=pool.submit(prepare_audio,source,tmp_path/'b.wav',checkpoint_dir=tmp_path/'cache')
        finish.set(); first.result(5); assert second.result(5)['cache_hit']
    assert calls==[1]
    assert (tmp_path/'a.wav').read_bytes()==(tmp_path/'b.wav').read_bytes()


def test_pcm_wait_cancel(tmp_path):
    from vnvoice.decoded_audio_cache import _single_flight
    token=threading.Event(); entered=threading.Event()
    def wait():
        entered.set()
        with pytest.raises(InterruptedError):
            with _single_flight(tmp_path/'a',tmp_path/'cache',token): pytest.fail('entered')
    with _single_flight(tmp_path/'a',tmp_path/'cache',None):
        with ThreadPoolExecutor(1) as pool:
            future=pool.submit(wait); assert entered.wait(2); token.set(); future.result(3)


def test_stale_timer_cannot_reclaim_new_lease(monkeypatch):
    from vnvoice import region_model_cache as c
    timers=[]; calls=[]
    class Timer:
        def __init__(self,delay,fn): self.fn=fn; timers.append(self)
        def start(self): pass
        def cancel(self): pass
    monkeypatch.setattr(c,'Timer',Timer)
    monkeypatch.setattr(c,'reclaim',lambda *a,**k:calls.append(1))
    try:
        c._schedule_expiry(); c._schedule_expiry()
        timers[0].fn(); assert calls==[]
        timers[1].fn(); assert calls==[1]
    finally: c.release()


def test_pressure_recovery(monkeypatch):
    import gc
    samples=iter([{'available':128*1024**2},{'available':1024**3}])
    monkeypatch.setattr(r,'memory_snapshot',lambda:next(samples))
    calls=[]; monkeypatch.setattr(gc,'collect',lambda:calls.append(1))
    before=r.resource_status()['pressure_recoveries']
    with r.model_scope(): pass
    assert calls==[1]
    assert r.resource_status()['pressure_recoveries']==before+1


def test_gui_busy_auto_wait(tmp_path):
    from vnvoice.gui_task_runtime import gui_task_scope
    from vnvoice.production_runtime import ProjectLock
    guard=ProjectLock(tmp_path/'gui_execution.lock'); guard.acquire()
    waiting=threading.Event()
    def run():
        with gui_task_scope('next',tmp_path,wait_seconds=3,on_wait=lambda _:waiting.set()):
            return True
    with ThreadPoolExecutor(1) as pool:
        future=pool.submit(run)
        try: assert waiting.wait(2)
        finally: guard.release()
        assert future.result(5)


def test_gui_busy_wait_cancel(tmp_path):
    from vnvoice.gui_task_runtime import gui_task_scope
    from vnvoice.production_runtime import ProjectLock
    guard=ProjectLock(tmp_path/'gui_execution.lock'); guard.acquire()
    waiting=threading.Event(); token=threading.Event()
    def run():
        with pytest.raises(InterruptedError):
            with gui_task_scope('next',tmp_path,wait_seconds=3,cancel=token,on_wait=lambda _:waiting.set()):
                pytest.fail('must not run')
    try:
        with ThreadPoolExecutor(1) as pool:
            future=pool.submit(run); assert waiting.wait(2); token.set(); future.result(3)
    finally: guard.release()
