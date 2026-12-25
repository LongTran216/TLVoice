from concurrent.futures import ThreadPoolExecutor
from threading import Event, Barrier
import pytest
from vnvoice import timeline_media as tm
from vnvoice.task_runtime import TaskCancelled

@pytest.fixture(autouse=True)
def clear():
    tm._viewport_frame.cache_clear()
    yield
    tm._viewport_frame.cache_clear()

def test_concurrent_exact_frame(tmp_path, monkeypatch):
    p=tmp_path/'source'; p.touch()
    started=Event(); release=Event(); gate=Barrier(8); calls=[]
    def run(args):
        calls.append(1); started.set()
        assert release.wait(5)
        return b'frame'
    monkeypatch.setattr(tm,'_run',run)
    def get():
        gate.wait(timeout=5)
        return tm._viewport_frame(str(p),1,50)
    with ThreadPoolExecutor(max_workers=8) as pool:
        jobs=[pool.submit(get) for _ in range(8)]
        assert started.wait(5)
        release.set()
        assert [j.result(timeout=5) for j in jobs]==[b'frame']*8
    assert len(calls)==1

def test_cancel_waiter(tmp_path, monkeypatch):
    p=tmp_path/'source'; p.touch()
    started=Event(); release=Event(); token=Event()
    def run(args):
        started.set(); assert release.wait(5); return b'frame'
    monkeypatch.setattr(tm,'_run',run)
    with ThreadPoolExecutor(max_workers=2) as pool:
        leader=pool.submit(tm._viewport_frame,str(p),1,50)
        try:
            assert started.wait(5)
            waiter=pool.submit(tm.cancellable_preview,token,tm._viewport_frame,str(p),1,50)
            token.set()
            with pytest.raises(TaskCancelled): waiter.result(timeout=2)
        finally:
            release.set()
        assert leader.result(timeout=2)==b'frame'

def test_changed_during_decode_not_cached(tmp_path, monkeypatch):
    p=tmp_path/'source'; p.write_bytes(b'a'); calls=[]
    def run(args):
        calls.append(1)
        if len(calls)==1: p.write_bytes(b'changed')
        return p.read_bytes()
    monkeypatch.setattr(tm,'_run',run)
    with pytest.raises(OSError): tm._viewport_frame(str(p),1,50)
    assert tm._viewport_frame(str(p),1,50)==b'changed'
    assert tm._viewport_frame(str(p),1,50)==b'changed'
    assert len(calls)==2

def test_failure_can_retry(tmp_path, monkeypatch):
    p=tmp_path/'source'; p.touch(); calls=[]
    def run(args):
        calls.append(1)
        if len(calls)==1: raise OSError('temporary')
        return b'frame'
    monkeypatch.setattr(tm,'_run',run)
    with pytest.raises(OSError): tm._viewport_frame(str(p),1,50)
    assert tm._viewport_frame(str(p),1,50)==b'frame'
    assert len(calls)==2

def test_concurrent_waveform(tmp_path, monkeypatch):
    from time import sleep
    p=tmp_path/'source'; p.touch()
    monkeypatch.setenv('VNVOICE_DISABLE_PREVIEW_CACHE','1')
    gate=Barrier(8); calls=[]
    def stream(*args):
        calls.append(1); sleep(.1); return [.2]*512
    monkeypatch.setattr(tm,'_stream_peaks',stream)
    tm.viewport_audio.cache_clear()
    def get():
        gate.wait(timeout=5)
        return tm.viewport_audio(str(p),1,0,1000)
    try:
        with ThreadPoolExecutor(max_workers=8) as pool:
            results=list(pool.map(lambda _:get(),range(8)))
        assert results==[[.2]*512]*8
        assert len(calls)==1
        results[0].clear()
        assert len(tm.viewport_audio(str(p),1,0,1000))==512
    finally:
        tm.viewport_audio.cache_clear()
