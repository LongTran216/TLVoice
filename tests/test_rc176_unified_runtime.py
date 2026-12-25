import threading
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace
import pytest
from vnvoice import resource_runtime as r


def test_reclaim_never_inside_active_scope(monkeypatch):
    monkeypatch.setattr(r, 'memory_snapshot', lambda: {'available': 2**30})
    monkeypatch.setattr(r, '_profile', 'eco')
    from vnvoice import production_runtime, service
    monkeypatch.setattr(service, 'engine', SimpleNamespace(ready=True))
    calls=[]
    monkeypatch.setattr(production_runtime,'release_tts',lambda: calls.append(1))
    # Generic admission may reclaim idle TTS *before* work starts (RC438).
    # A live TTS scope must not evict its own engine.
    with r.model_scope(task='TTS'):
        assert not r.reclaim_idle_tts()
        assert not calls
    assert r.reclaim_idle_tts()
    assert calls == [1]


def test_child_budget_cannot_grow(monkeypatch):
    monkeypatch.setattr(r, '_worker_cpu_limit', None)
    monkeypatch.setattr(r, '_profile', 'performance')
    monkeypatch.setattr(r.os,'cpu_count',lambda: 16)
    monkeypatch.setattr(r.os,'sched_getaffinity',lambda _: set(range(16)), raising=False)
    r.set_worker_cpu_limit(2)
    assert r.cpu_budget(snapshot={'available': 10*2**30}) == 2
    assert r.cpu_budget(snapshot={'available': 1*2**30}) == 1
    with pytest.raises(ValueError): r.set_worker_cpu_limit(0)
    r.set_worker_cpu_limit(None)
    assert r.cpu_budget(snapshot=None) == 8


def test_worker_environment_is_copy():
    base={'OMP_NUM_THREADS':'99','OTHER':'keep'}
    env=r.worker_environment(2,base)
    assert base['OMP_NUM_THREADS']=='99'
    assert env['OTHER']=='keep'
    assert all(env[k]=='2' for k in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS','NUMEXPR_NUM_THREADS','BLIS_NUM_THREADS'))


def test_concurrent_evidence_one_inference(tmp_path, monkeypatch):
    from vnvoice.asr_evidence_cache import evidence
    from vnvoice.video_tools import Cue
    monkeypatch.setattr(r,'memory_snapshot',lambda:None)
    wav=tmp_path/'audio'; wav.write_bytes(b'audio')
    model=tmp_path/'model'; model.write_bytes(b'model')
    entered=threading.Event(); release=threading.Event(); calls=[]
    def compute():
        calls.append(1); entered.set(); assert release.wait(5)
        return [dict(row=1,reference_text='text',event='speech')]
    def run(cancel=None):
        return evidence(wav,[Cue(0,1000,'text')],[0],'sensevoice','zh',model,compute,checkpoint_dir=tmp_path/'cache',cancel=cancel)
    with ThreadPoolExecutor(2) as pool:
        first=pool.submit(run); assert entered.wait(3)
        second=pool.submit(run); release.set()
        assert first.result(5)==second.result(5)
    assert calls==[1]


def test_evidence_hit_does_not_require_model_admission(tmp_path,monkeypatch):
    from vnvoice.asr_evidence_cache import evidence
    from vnvoice.video_tools import Cue
    wav=tmp_path/'audio'; wav.write_bytes(b'audio')
    model=tmp_path/'model'; model.write_bytes(b'model')
    monkeypatch.setattr(r,'memory_snapshot',lambda:None)
    args=(wav,[Cue(0,1000,'text')],[0],'sensevoice','zh',model)
    def compute(): return [dict(row=1,reference_text='text',event='speech')]
    expected=evidence(*args,compute,checkpoint_dir=tmp_path/'cache')
    monkeypatch.setattr(r,'memory_snapshot',lambda:{'available':128*1024**2})
    def fail(): pytest.fail('cache hit must not perform inference')
    assert evidence(*args,fail,checkpoint_dir=tmp_path/'cache')==expected


def test_evidence_wait_cancel(tmp_path,monkeypatch):
    from vnvoice.asr_evidence_cache import evidence
    from vnvoice.video_tools import Cue
    monkeypatch.setattr(r,'memory_snapshot',lambda:None)
    wav=tmp_path/'audio'; wav.write_bytes(b'audio')
    model=tmp_path/'model'; model.write_bytes(b'model')
    stop=threading.Event(); entered=threading.Event()
    def run():
        entered.set()
        with pytest.raises(InterruptedError):
            evidence(wav,[Cue(0,1000,'text')],[0],'sensevoice','zh',model,
                     lambda: pytest.fail('cancelled waiter must not infer'),
                     checkpoint_dir=tmp_path/'cache',cancel=stop)
    with r.model_scope():
        with ThreadPoolExecutor(1) as pool:
            future=pool.submit(run); assert entered.wait(2); stop.set(); future.result(5)
    assert r.resource_status()['active_model_scopes']==0
