from contextlib import contextmanager
from threading import Event
from unittest.mock import Mock
import pytest
from vnvoice import local_ai_runtime as rt, resource_runtime as resources


def fake_scope(monkeypatch, events):
    @contextmanager
    def scope(**kwargs):
        assert kwargs['external'] and kwargs['task']=='Qwen'
        events.append('admit')
        try: yield
        finally: events.append('release')
    monkeypatch.setattr(resources,'model_scope',scope)
    monkeypatch.setattr(resources,'cpu_budget',lambda *a:2)


def test_lazy_no_admission(monkeypatch):
    events=[]; fake_scope(monkeypatch,events)
    monkeypatch.setattr(rt,'start',Mock(side_effect=AssertionError('unneeded')))
    with rt.ManagedSession() as s: pass
    assert events==[] and s.metrics['requests']==0


def test_lease_covers_start_requests_stop(monkeypatch):
    events=[];fake_scope(monkeypatch,events)
    monkeypatch.setattr(rt,'start',lambda **kw:events.append('start') or 'proc')
    monkeypatch.setattr(rt,'stop',lambda p:events.append('stop'))
    with rt.ManagedSession() as s:
        for _ in range(2): assert s.request(lambda:events.append('request') or 1)==1
    assert events==['admit','start','request','request','stop','release']
    assert s.metrics['owned_service'] and s.metrics['requests']==2 and s.metrics['cpu_threads']==2


def test_start_failure_releases(monkeypatch):
    events=[];fake_scope(monkeypatch,events)
    monkeypatch.setattr(rt,'start',Mock(side_effect=RuntimeError('start failed')))
    stop=Mock();monkeypatch.setattr(rt,'stop',stop)
    with pytest.raises(RuntimeError):
        with rt.ManagedSession() as s:s.ensure_started()
    assert events==['admit','release'];stop.assert_not_called()


def test_request_failure_releases(monkeypatch):
    events=[];fake_scope(monkeypatch,events)
    monkeypatch.setattr(rt,'start',lambda **kw:'proc')
    monkeypatch.setattr(rt,'stop',lambda p:events.append('stop'))
    with pytest.raises(ValueError):
        with rt.ManagedSession() as s:s.request(Mock(side_effect=ValueError('bad')))
    assert events==['admit','stop','release'] and s.metrics['requests']==1


def test_cancel_before_request(monkeypatch):
    events=[];fake_scope(monkeypatch,events);cancel=Event()
    monkeypatch.setattr(rt,'start',lambda **kw:'proc')
    monkeypatch.setattr(rt,'stop',lambda p:events.append('stop'))
    with pytest.raises(InterruptedError):
        with rt.ManagedSession(cancel) as s:
            s.ensure_started();cancel.set();s.request(Mock(side_effect=AssertionError('cancelled')))
    assert events==['admit','stop','release'] and s.metrics['requests']==0


def test_shutdown_failure_releases(monkeypatch):
    events=[];fake_scope(monkeypatch,events)
    monkeypatch.setattr(rt,'start',lambda **kw:'proc')
    monkeypatch.setattr(rt,'stop',Mock(side_effect=OSError('stop failed')))
    with pytest.raises(OSError):
        with rt.ManagedSession() as s:s.ensure_started()
    assert events==['admit','release']


def test_borrowed_service_not_owned(monkeypatch):
    events=[];fake_scope(monkeypatch,events)
    monkeypatch.setattr(rt,'start',lambda **kw:None)
    with rt.ManagedSession() as s:s.ensure_started()
    assert not s.metrics['owned_service'] and events==['admit','release']


def test_real_admission_and_cpu_ceiling(tmp_path, monkeypatch):
    from vnvoice import config
    monkeypatch.setattr(config,'DATA_DIR',tmp_path)
    monkeypatch.setattr(resources,'memory_snapshot',lambda:{'available':8*2**30,'total':16*2**30,'rss':0})
    def launch(**kwargs):
        assert resources.current_model_task()=='Qwen'
        assert resources.resource_status()['active_model_scopes']==1
        assert resources.cpu_budget(8)==1
        return 'proc'
    monkeypatch.setattr(rt,'start',launch)
    def stop(p):
        assert resources.current_model_task()=='Qwen'
    monkeypatch.setattr(rt,'stop',stop)
    with resources.task_cpu_ceiling(1):
        with rt.ManagedSession() as s:s.ensure_started()
    assert resources.current_model_task() is None
    assert resources.resource_status()['active_model_scopes']==0


def test_launch_uses_shared_thread_budget(tmp_path,monkeypatch):
    import socket
    exe=rt.executable(tmp_path);exe.parent.mkdir(parents=True);exe.touch()
    model=rt.model_path(tmp_path);model.parent.mkdir(parents=True);model.touch()
    monkeypatch.setattr(rt,'ready',Mock(side_effect=[False,True]))
    monkeypatch.setattr(rt,'available_ram',lambda:8*2**30)
    class Sock:
        def __enter__(self):return self
        def __exit__(self,*a):pass
        def connect_ex(self,*a):return 1
    monkeypatch.setattr(socket,'socket',Sock)
    monkeypatch.setattr(resources,'cpu_budget',lambda *a:3)
    proc=Mock();proc.poll.return_value=None
    popen=Mock(return_value=proc);monkeypatch.setattr(rt.subprocess,'Popen',popen)
    assert rt.start(tmp_path)==proc
    args=popen.call_args.args[0];env=popen.call_args.kwargs['env']
    assert args[args.index('-t')+1]=='3' and env['OMP_NUM_THREADS']=='3'
    assert args[args.index('-ngl')+1]=='0'
