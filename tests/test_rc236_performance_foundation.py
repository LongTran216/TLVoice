import pytest
from vnvoice import resource_runtime as runtime, region_model_cache as models
from vnvoice.progress_events import PhaseRateEstimator


def test_admission_ceiling(monkeypatch):
    memory = {'available': 8*2**30}
    monkeypatch.setattr(runtime, 'memory_snapshot', lambda: memory)
    monkeypatch.setattr(runtime.os, 'cpu_count', lambda: 16)
    monkeypatch.setattr(runtime.os, 'sched_getaffinity', lambda _: set(range(16)), raising=False)
    monkeypatch.setattr(runtime, '_profile', 'eco')
    monkeypatch.setattr(runtime, '_worker_cpu_limit', None)
    with runtime.model_scope(task='test'):
        assert runtime.cpu_budget() == 5
        runtime.set_performance_profile('performance')
        assert runtime.cpu_budget() == 5
        memory['available'] = 2**30
        assert runtime.cpu_budget() == 1
        memory['available'] = 8*2**30
    assert runtime.cpu_budget() == 8


def test_shared_model_identity_and_release(tmp_path, monkeypatch):
    monkeypatch.setattr(runtime, '_profile', 'balanced')
    monkeypatch.setattr(runtime, 'memory_snapshot', lambda: {'available': 8*2**30})
    monkeypatch.setattr(models, 'memory_snapshot', runtime.memory_snapshot)
    (tmp_path/'model.bin').write_bytes(b'model')
    loads=[]
    def factory(*args, **kwargs):
        loads.append(kwargs)
        return object()
    models.release()
    try:
        with runtime.model_scope(task='transcribe_video'):
            a, hit = models.acquire(factory, str(tmp_path), 2)
            assert not hit
        with runtime.model_scope(task='recognize_region'):
            b, hit = models.acquire(factory, str(tmp_path), 2)
            assert hit and a is b
        assert len(loads)==1
        with runtime.model_scope(task='other'):
            assert not models.status()['cached']
        with pytest.raises(RuntimeError):
            with runtime.model_scope(task='transcribe_video'):
                models.acquire(factory, str(tmp_path), 2)
                raise RuntimeError('inference failed')
        assert not models.status()['cached'] and len(loads)==2
    finally:
        models.release()


def test_phase_eta():
    now=[0.]
    rate=PhaseRateEstimator(lambda:now[0])
    for i in range(4):
        now[0]=float(i)
        value=rate.observe(i,10)
        assert value == (7 if i==3 else None)
    assert rate.observe(3,10) is None
    assert rate.observe(2,10) is None
    assert rate.observe(3,20) is None
    assert rate.observe(float('nan'),20) is None
    assert rate.observe(20,20) is None


def test_library_no_duplicate_reconcile(tmp_path, monkeypatch):
    from vnvoice import db, voice_storage
    from vnvoice.voice_scan_worker import library_operation
    monkeypatch.setattr(db,'DB_PATH',tmp_path/'voices.sqlite')
    db.init_db()
    folder=tmp_path/'voices'; folder.mkdir()
    (folder/'a.wav').write_bytes(b'test')
    first=library_operation((str(folder),'refresh',(),None))
    assert len(first['voices']) == 1
    previous=(first['signature'], first['voices'],first['statuses'])
    original=voice_storage.reconcile_voice_library
    calls=[]
    def reconcile(*a,**kw):
        calls.append(1); return original(*a,**kw)
    monkeypatch.setattr(voice_storage,'reconcile_voice_library',reconcile)
    for _ in range(5):
        assert library_operation((str(folder),'auto',(),previous))=={'unchanged':True}
    assert not calls
    (folder/'b.wav').write_bytes(b'test2')
    second=library_operation((str(folder),'auto',(),previous))
    assert len(second['voices'])==2 and len(calls)==1


def test_cache_counter():
    from vnvoice.cache_telemetry import snapshot, delta
    from vnvoice.recognition_performance import EvidenceCache
    before=snapshot()
    c=EvidenceCache(None,'independent',{})
    assert c.run([1],lambda:'a')=='a'
    assert c.run([1],lambda:pytest.fail('duplicate computation'))=='a'
    diff=delta(before,snapshot())['regional_evidence']
    assert diff['hit']==1 and diff['miss']==1
