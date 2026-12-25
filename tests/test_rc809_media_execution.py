from concurrent.futures import ThreadPoolExecutor
from threading import Event, Lock
import pytest
from vnvoice import media_execution as me, timeline_media as tm


def test_concurrency_bound(monkeypatch):
    monkeypatch.setattr(me,'background_cpu_budget',lambda _:2)
    entered=0; peak=0; lock=Lock(); release=Event(); two=Event()
    def work():
        nonlocal entered,peak
        with me.preview_slot(lambda:None):
            with lock:
                entered+=1; peak=max(peak,entered)
                if entered==2: two.set()
            assert release.wait(5)
            with lock: entered-=1
    with ThreadPoolExecutor(6) as pool:
        jobs=[pool.submit(work) for _ in range(6)]
        try:
            assert two.wait(3)
            assert peak==2
        finally: release.set()
        for job in jobs: job.result(timeout=5)
    assert peak==2 and me._active==0


def test_cancel_waiter_and_release_on_error(monkeypatch):
    monkeypatch.setattr(me,'background_cpu_budget',lambda _:1)
    cancel=Event(); waiting=Event()
    def check():
        waiting.set()
        if cancel.is_set(): raise InterruptedError
    with ThreadPoolExecutor(1) as pool:
        with me.preview_slot(lambda:None):
            def work():
                with me.preview_slot(check): pytest.fail('cancelled waiter entered')
            job=pool.submit(work)
            assert waiting.wait(2); cancel.set()
            with pytest.raises(InterruptedError): job.result(timeout=2)
    with pytest.raises(ValueError):
        with me.preview_slot(lambda:None): raise ValueError
    assert me._active==0


def test_both_preview_paths_share_admission(monkeypatch):
    monkeypatch.setattr(me,'background_cpu_budget',lambda _:1)
    def run(*args):
        assert me._active==1
        return 'ok'
    monkeypatch.setattr(tm,'_run_admitted',run)
    monkeypatch.setattr(tm,'_stream_peaks_admitted',run)
    assert tm._run([])=='ok'
    assert tm._stream_peaks('x',0,1,1,1)=='ok'
    assert me._active==0
