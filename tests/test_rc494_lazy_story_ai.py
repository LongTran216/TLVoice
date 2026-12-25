from threading import Event
from unittest.mock import Mock
from contextlib import contextmanager
import pytest
from vnvoice import local_ai_runtime as rt, story_scene_ai as scene, resource_runtime
from test_rc466_scene_ai import fixture, reply

@pytest.fixture
def setup(tmp_path,monkeypatch):
    monkeypatch.setattr(rt,'ROOT',tmp_path)
    monkeypatch.setattr(rt,'ready',lambda:False)
    for p in (rt.model_path(tmp_path),rt.executable(tmp_path)):
        p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b'test')
    start=Mock(return_value='owned');stop=Mock();req=Mock(side_effect=lambda *a,**kw:reply())
    monkeypatch.setattr(rt,'start',start);monkeypatch.setattr(rt,'stop',stop)
    monkeypatch.setattr(scene,'request_scene',req)
    @contextmanager
    def scope(**kw):yield
    monkeypatch.setattr(resource_runtime,'model_scope',scope)
    source,rows=fixture()
    return source,rows,tmp_path/'db',start,stop,req

def test_full_resume_no_start(setup):
    source,rows,p,start,stop,req=setup
    out,s=rt.managed_review(source,rows,checkpoint=p)
    assert s['calls']==2 and start.call_count==1 and stop.call_count==1
    out2,s2=rt.managed_review(source,rows,checkpoint=p,budget=0)
    assert out==out2 and s2['cached_calls']==2 and s2['calls']==0
    assert start.call_count==stop.call_count==1 and req.call_count==2
    assert s2['local_ai_resource']['startup_seconds']==0

def test_partial_resume(setup):
    source,rows,p,start,stop,req=setup
    _,s=rt.managed_review(source,rows,checkpoint=p,budget=1)
    assert s['remaining_groups']==1 and s['calls']==1
    out,s=rt.managed_review(source,rows,checkpoint=p,budget=1)
    assert s['cached_calls']==1 and s['calls']==1 and out[3].speaker=='Mã Thống'
    assert req.call_args.kwargs['verify'] is True

def test_empty_no_hash_or_service(setup,monkeypatch):
    source,rows,p,start,stop,req=setup
    for r in rows:r.review='confirmed'
    monkeypatch.setattr(rt,'prepare_checkpoint',Mock(side_effect=AssertionError('hash')))
    _,s=rt.managed_review(source,rows,checkpoint=p)
    assert s['eligible']==0 and not start.called and not req.called and not p.exists()

def test_zero_budget_no_checkpoint_no_start(setup):
    source,rows,p,start,stop,req=setup
    _,s=rt.managed_review(source,rows,budget=0)
    assert s['budget_exhausted'] and not start.called

def test_external_no_cache(setup,monkeypatch):
    source,rows,p,start,stop,req=setup
    rt.managed_review(source,rows,checkpoint=p)
    monkeypatch.setattr(rt,'ready',lambda:True);start.return_value=None
    _,s=rt.managed_review(source,rows,checkpoint=p)
    assert s['checkpoint_unverified_service'] and s['calls']==2 and s['cached_calls']==0
    assert stop.call_args.args==(None,)

def test_external_race_aborts_without_mixing(setup):
    source,rows,p,start,stop,req=setup
    rt.managed_review(source,rows,checkpoint=p,budget=1)
    start.return_value=None
    with pytest.raises(RuntimeError,match='Unverified service'):
        rt.managed_review(source,rows,checkpoint=p)
    assert req.call_count==1
    start.return_value='owned'
    _,s=rt.managed_review(source,rows,checkpoint=p)
    assert s['cached_calls']==1 and s['calls']==1

def test_cancel_before_start_no_lease(monkeypatch):
    e=Event();e.set();start=Mock();monkeypatch.setattr(rt,'start',start)
    with rt.ManagedSession(e) as session:
        with pytest.raises(InterruptedError):session.ensure_started()
    assert not start.called

def test_invalid_source_no_hash(setup,monkeypatch):
    source,rows,p,start,stop,req=setup
    monkeypatch.setattr(rt,'prepare_checkpoint',Mock(side_effect=AssertionError('hash')))
    with pytest.raises(ValueError):rt.managed_review(source+'x',rows,checkpoint=p)
    assert not start.called
