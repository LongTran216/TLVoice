import threading
from types import SimpleNamespace as NS
import pytest
from vnvoice import resource_runtime as r, process_admission as a, region_model_cache as w, rapid_model_cache as o
from vnvoice.production_runtime import ProjectLock
from vnvoice.performance_monitor import PerformanceMonitor

@pytest.mark.parametrize('cache',[w,o])
@pytest.mark.parametrize('cancelled',[False,True])
def test_preflight_preserves_unrelated_warm_cache(cache,cancelled,tmp_path,monkeypatch):
    mem={'available':8*2**30,'total':16*2**30}
    for m in (r,w,o): monkeypatch.setattr(m,'memory_snapshot',lambda:mem)
    monkeypatch.setattr(r,'_profile','balanced')
    monkeypatch.setattr(r,'_has_loaded_tts',lambda:False)
    for name in ('model.bin','det.onnx','cls.onnx','rec.onnx'): (tmp_path/name).write_bytes(b'model')
    calls=[]
    def factory(*args,**kwargs): calls.append(1); return object()
    def get(): return w.acquire(factory,tmp_path,2)[0] if cache is w else o.acquire(tmp_path,2,factory)
    task='recognize_region' if cache is w else 'preview_ocr'
    token=threading.Event()
    def preflight():
        if cancelled: token.set()
        else: raise ValueError('bad input')
    w.release(); o.release()
    try:
        with r._local_model_scope(task=task): first=get()
        with pytest.raises(InterruptedError if cancelled else ValueError):
            with r._local_model_scope(task='unrelated',cancel=token,preflight=preflight): pytest.fail('entered')
        with r._local_model_scope(task=task): assert get() is first
        assert len(calls)==1
    finally: w.release(); o.release()

@pytest.mark.parametrize('cancelled',[False,True])
def test_waiting_parent_reduces_background_budget(tmp_path,monkeypatch,cancelled):
    held=ProjectLock(tmp_path/'gui_execution.lock'); held.acquire()
    waiting=threading.Event(); cancel=threading.Event(); outcomes=[]
    monkeypatch.setattr(r,'cpu_budget',lambda limit:limit)
    def run():
        try:
            with a.parent_admission(tmp_path,cancel=cancel,wait_seconds=3,on_wait=lambda _:waiting.set()): outcomes.append('entered')
        except InterruptedError: outcomes.append('cancelled')
    thread=threading.Thread(target=run); thread.start()
    try:
        assert waiting.wait(2)
        assert a.foreground_busy() and r.background_cpu_budget()==1
        if cancelled: cancel.set()
    finally:
        if cancelled: thread.join(4)
        held.release(); thread.join(4)
    assert not thread.is_alive()
    assert outcomes==['cancelled' if cancelled else 'entered']
    assert not a.foreground_busy() and r.background_cpu_budget()==2

def test_blocked_parent_clears_demand(tmp_path):
    held=ProjectLock(tmp_path/'gui_execution.lock'); held.acquire()
    try:
        with pytest.raises(a.AdmissionBusy):
            with a.parent_admission(tmp_path): pytest.fail('entered')
        assert not a.foreground_busy()
    finally: held.release()

def test_child_cannot_replace_parent_lease(tmp_path,monkeypatch):
    import vnvoice.config as cfg
    monkeypatch.setattr(cfg,'DATA_DIR',tmp_path)
    with a.parent_admission(tmp_path):
        original=a._local.lease
        with pytest.raises(a.AdmissionBusy):
            with a.child_admission({'invalid':True}): pytest.fail('entered')
        assert a._local.lease is original

@pytest.mark.parametrize('invalid',[True,1.5,'100'])
def test_invalid_ram_rss_not_coerced(monkeypatch,invalid):
    import psutil
    monkeypatch.setattr(psutil,'virtual_memory',lambda:NS(available=invalid))
    monkeypatch.setattr(psutil,'Process',lambda:NS(children=lambda **kw:[],memory_info=lambda:NS(rss=invalid)))
    data=PerformanceMonitor().finish()
    assert data['sample_count']==0 and data['sampled_min_available_ram_bytes'] is None
    assert data['sampled_peak_tree_rss_bytes'] is None

def test_first_preview_slot_needs_no_telemetry(monkeypatch):
    from vnvoice import media_execution as m
    monkeypatch.setattr(m,'background_cpu_budget',lambda _:pytest.fail('unnecessary probe'))
    with m.preview_slot(lambda:None): assert m._active==1
    assert m._active==0


def test_full_preview_slots_need_no_telemetry(monkeypatch):
    from vnvoice import media_execution as m
    monkeypatch.setattr(m,'_active',2)
    monkeypatch.setattr(m,'background_cpu_budget',lambda _:pytest.fail('unnecessary probe'))
    checks=[]
    def check():
        checks.append(1)
        if len(checks)==3: raise InterruptedError
    with pytest.raises(InterruptedError):
        with m.preview_slot(check): pytest.fail('entered full queue')
    assert m._active==2
