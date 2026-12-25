"""RC236 completion: process exclusion, history, migration and cache policy."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from threading import Event
import pytest

from vnvoice import resource_runtime as resources
from vnvoice.pipeline_eta import PipelineETA
from vnvoice.resource_forecast import ResourceHistory


def test_full_job_ceiling_restored_after_nested_scope(monkeypatch):
    monkeypatch.setattr(resources,'memory_snapshot',lambda:{'available':8*2**30})
    monkeypatch.setattr(resources,'_profile','performance')
    with resources.task_cpu_ceiling(2):
        with resources.model_scope():
            assert resources.cpu_budget() <= 2
        assert resources.cpu_budget() <= 2
    assert not hasattr(resources._local,'cpu_ceiling')


def test_history_requires_three_successful_measured_samples(tmp_path):
    p=tmp_path/'resource.json'; h=ResourceHistory(p)
    plan=dict(profile='balanced',cpu_threads=2,memory_tier='16GB',memory_at_start={'available':6*2**30})
    m=dict(sample_count=3,sampled_min_available_ram_bytes=2*2**30)
    assert not h.record('test',plan,m,1)
    for seconds in (3,6): assert h.record('test',plan,m,seconds)
    assert h.forecast('test',plan) is None
    assert h.record('test',plan,m,9)
    h=ResourceHistory(p); f=h.forecast('test',plan)
    assert f['historical_median_seconds']==6 and not f['low_headroom']
    plan['memory_at_start']['available']=4*2**30
    assert h.forecast('test',plan)['low_headroom']
    assert h.forecast('other',plan) is None
    p.write_text('{broken'); assert ResourceHistory(p).forecast('test',plan) is None


def test_pipeline_eta_only_with_matching_history_and_stable_rate():
    clock=[0.]
    eta=PipelineETA(['a','b'],lambda:clock[0])
    eta.restore({'eta_profile':['old'],'eta_history':{'b':9}},['new'])
    assert not eta.history
    eta.restore({'eta_profile':['new'],'eta_history':{'b':9,'a':False}},['new'])
    assert eta.history=={'b':9}
    for i in range(4):
        clock[0]=float(i)
        v=eta.observe('a',i,10,running=True)
    assert v==16
    eta.completed('b',{'status':'reused','elapsed_seconds':.1})
    assert eta.history['b']==9
    assert eta.observe('b',1,10,running=False) is None
    eta.completed('b',{'status':'executed','elapsed_seconds':8})
    assert eta.history['b']==8


def test_rapid_cache_reuse_and_incompatible_release(monkeypatch,tmp_path):
    from vnvoice import rapid_model_cache as cache
    memory={'available':8*2**30}
    monkeypatch.setattr(resources,'memory_snapshot',lambda:memory)
    monkeypatch.setattr(cache,'memory_snapshot',lambda:memory)
    monkeypatch.setattr(resources,'_profile','balanced')
    for name in ('det.onnx','cls.onnx','rec.onnx'):
        (tmp_path/name).write_bytes(b'fake')
    calls=[]
    def build(root,threads):
        calls.append(1); return object()
    cache.release()
    try:
        with resources.model_scope(task='preview_ocr'):
            first=cache.acquire(tmp_path,2,build)
        with resources.model_scope(task='recognize_visual'):
            assert cache.acquire(tmp_path,2,build) is first
            (tmp_path/'rec.onnx').write_bytes(b'changed')
            assert cache.acquire(tmp_path,2,build) is not first
        assert len(calls)==2
        with resources.model_scope(task='TTS'):
            assert not cache.status()['cached']
    finally: cache.release()


def test_tts_idle_expiry_generation(monkeypatch):
    from vnvoice import tts_idle, engine
    timers=[]; clock=[0.]
    class FakeTimer:
        def __init__(self,interval,fn): self.fn=fn; timers.append(self)
        def start(self): pass
        def cancel(self): pass
    monkeypatch.setattr(tts_idle,'Timer',FakeTimer)
    monkeypatch.setattr(tts_idle,'monotonic',lambda:clock[0])
    monkeypatch.setattr(resources,'memory_snapshot',lambda:{'available':8*2**30})
    e=engine.VieNeuEngine(); e._tts=object()
    with resources.MODEL_LOCK:
        tts_idle.touch(e); old=timers[-1]
        clock[0]=60; tts_idle.touch(e); assert timers[-1] is old
    clock[0]=100; old.fn(); assert e.ready
    current=timers[-1]
    clock[0]=241; current.fn(); assert not e.ready
    tts_idle.release(e)


def _db_fixture(tmp_path,monkeypatch):
    from vnvoice import db
    monkeypatch.setattr(db,'DB_PATH',tmp_path/'voice.db'); db.init_db()
    src=tmp_path/'old';src.mkdir();dest=tmp_path/'new';dest.mkdir()
    for name in ('a','b'):
        (src/(name+'.wav')).write_bytes(name.encode()*4096)
        db.add_voice(name,str(src/(name+'.wav')))
    return db,src,dest


def test_migrate_preflights_all_collisions(tmp_path,monkeypatch):
    from vnvoice.voice_storage import migrate_voice_library
    db,src,dest=_db_fixture(tmp_path,monkeypatch)
    (dest/'b.wav').write_bytes(b'keep')
    with pytest.raises(FileExistsError): migrate_voice_library(dest)
    assert (dest/'b.wav').read_bytes()==b'keep' and not (dest/'a.wav').exists()
    assert all(Path(v['reference_path']).parent==src for v in db.list_voices())


def test_migrate_cancel_and_success(tmp_path,monkeypatch):
    from vnvoice.voice_storage import migrate_voice_library
    db,src,dest=_db_fixture(tmp_path,monkeypatch);cancel=Event()
    with pytest.raises(InterruptedError):
        migrate_voice_library(dest,cancel=cancel,progress=lambda *_:cancel.set())
    assert not list(dest.iterdir())
    assert all(Path(v['reference_path']).parent==src for v in db.list_voices())
    assert migrate_voice_library(dest)==2
    assert all(Path(v['reference_path']).parent==dest for v in db.list_voices())
    assert (src/'a.wav').read_bytes()==(dest/'a.wav').read_bytes()
    assert migrate_voice_library(dest)==0


def test_migrate_concurrent_db_change_rolls_back(tmp_path,monkeypatch):
    from vnvoice.voice_storage import migrate_voice_library
    db,src,dest=_db_fixture(tmp_path,monkeypatch); updated=[]
    def edit(*_):
        if not updated:
            updated.append(1); db.add_voice('a',str(src/'b.wav'))
    with pytest.raises(RuntimeError,match='thay đổi'):
        migrate_voice_library(dest,progress=edit)
    assert not list(dest.iterdir())
    assert db.get_voice('a')['reference_path']==str(src/'b.wav')


def test_direct_scope_obeys_gui_cross_process_gate(tmp_path,monkeypatch):
    from vnvoice import config
    from vnvoice.process_admission import parent_admission, AdmissionBusy
    monkeypatch.setattr(config,'DATA_DIR',tmp_path)
    env=dict(os.environ,VNVOICE_DATA_DIR=str(tmp_path))
    code='''from vnvoice.config import DATA_DIR
from vnvoice.process_admission import parent_admission, AdmissionBusy
try:
    with parent_admission(DATA_DIR): pass
except AdmissionBusy: raise SystemExit(7)
'''
    with resources.model_scope(task='test'):
        child=subprocess.run([sys.executable,'-c',code],env=env,timeout=10)
        assert child.returncode==7
    assert subprocess.run([sys.executable,'-c',code],env=env,timeout=10).returncode==0


def test_delegated_worker_blocks_new_owner_after_parent_crash(tmp_path):
    """Real OS processes; no AI engines. Simulate abrupt termination of parent."""
    env=dict(os.environ,VNVOICE_DATA_DIR=str(tmp_path))
    worker = '''import json,time,sys
from pathlib import Path
from vnvoice.process_admission import child_admission
p=Path(sys.argv[1]); ticket=json.loads(p.read_text())
with child_admission(ticket):
    p.with_name('ready').write_text('ready'); time.sleep(30)
'''
    supervisor = '''import json,os,subprocess,sys,time
from pathlib import Path
from vnvoice.config import DATA_DIR
from vnvoice.process_admission import parent_admission,worker_ticket
with parent_admission(DATA_DIR):
    p=DATA_DIR/'ticket.json'; p.write_text(json.dumps(worker_ticket()))
    child=subprocess.Popen([sys.executable,'-c',sys.argv[1],str(p)])
    limit=time.monotonic()+8
    while not (DATA_DIR/'ready').exists() and time.monotonic()<limit: time.sleep(.02)
    if not (DATA_DIR/'ready').exists(): child.kill(); raise SystemExit(8)
    os._exit(0)
'''
    parent=subprocess.Popen([sys.executable,'-c',supervisor,worker],env=env)
    try:
        assert parent.wait(timeout=15)==0
        from vnvoice.process_admission import parent_admission
        # If still alive, child retains worker lock; the new owner waits for watchdog.
        started=time.monotonic()
        with parent_admission(tmp_path,wait_seconds=5):
            assert time.monotonic()-started<5
    finally:
        if parent.poll() is None: parent.kill(); parent.wait()
