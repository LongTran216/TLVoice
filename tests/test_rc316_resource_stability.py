import json
from threading import Event
from types import SimpleNamespace
import pytest
from vnvoice import resource_runtime as r
from vnvoice.performance_monitor import PerformanceMonitor
from vnvoice.resource_forecast import ResourceHistory
from vnvoice.gui_task_runtime import gui_task_scope
from vnvoice.job_manager import JobStore


def plan():
    return dict(profile='balanced',cpu_threads=2,memory_tier='16GB',memory_at_start={'available':6*2**30})


def test_malformed_history_is_optional(tmp_path):
    p=tmp_path/'history.json'
    key=ResourceHistory.key('test',plan())
    p.write_text(json.dumps({'schema':1,'tasks':{key:[{'seconds':10**400,'ram_drop':0},{'seconds':3,'ram_drop':2,'junk':'ignored'}]}}))
    h=ResourceHistory(p)
    assert h.data[key]==[{'seconds':3,'ram_drop':2}]
    assert h.forecast('test',plan()) is None
    p.write_text('['*2000+']'*2000)
    assert not ResourceHistory(p).data


def test_partial_rss_does_not_invalidate_ram(monkeypatch):
    import psutil
    def denied(): raise psutil.AccessDenied()
    parent=SimpleNamespace(memory_info=lambda:SimpleNamespace(rss=200),children=lambda **k:[SimpleNamespace(memory_info=denied)])
    monkeypatch.setattr(psutil,'Process',lambda:parent)
    monkeypatch.setattr(psutil,'virtual_memory',lambda:SimpleNamespace(available=1000))
    m=PerformanceMonitor(); data=m.finish()
    assert data['ram_sample_count']==1 and data['sampled_min_available_ram_bytes']==1000
    assert data['partial_rss_sample_count']==1 and data['sampled_peak_tree_rss_bytes'] is None


def test_ram_missing_rss_still_reported(monkeypatch,tmp_path):
    import psutil
    def denied(): raise psutil.AccessDenied()
    monkeypatch.setattr(psutil,'virtual_memory',denied)
    monkeypatch.setattr(psutil,'Process',lambda:SimpleNamespace(memory_info=lambda:SimpleNamespace(rss=200),children=lambda **k:[]))
    m=PerformanceMonitor(); m.sample(); m.sample(); data=m.finish()
    assert data['rss_sample_count']==3 and data['sampled_peak_tree_rss_bytes']==200
    assert data['ram_sample_count']==0
    assert not ResourceHistory(tmp_path/'h.json').record('test',plan(),data,3)


def test_history_requires_ram_samples(tmp_path):
    h=ResourceHistory(tmp_path/'h.json')
    assert not h.record('test',plan(),dict(sample_count=9,ram_sample_count=2,sampled_min_available_ram_bytes=10),3)
    assert not h.record('test',plan(),dict(sample_count='bad',sampled_min_available_ram_bytes=10),3)


def test_cancel_during_preflight_prevents_admission(monkeypatch):
    token=Event()
    monkeypatch.setattr(r,'protect_model_load',lambda **k:pytest.fail('unnecessary memory recovery'))
    with pytest.raises(InterruptedError):
        with r.model_scope(cancel=token,preflight=token.set): pytest.fail('entered')
    assert r.resource_status()['active_model_scopes']==0


def test_optional_monitor_failure_does_not_fail_job(tmp_path,monkeypatch):
    def fail(self): raise RuntimeError('monitor unavailable')
    monkeypatch.setattr(PerformanceMonitor,'start',fail)
    with gui_task_scope('test',tmp_path): pass
    assert JobStore(tmp_path/'gui_tasks.sqlite3').list()[0]['state']=='completed'


def test_cancel_during_forecast_no_work(tmp_path,monkeypatch):
    token=Event()
    monkeypatch.setattr(ResourceHistory,'forecast',lambda *a:{'low_headroom':False})
    with pytest.raises(InterruptedError):
        with gui_task_scope('test',tmp_path,cancel=token,on_forecast=lambda _:token.set()): pytest.fail('entered')
    assert JobStore(tmp_path/'gui_tasks.sqlite3').list()[0]['state']=='cancelled'
    with gui_task_scope('next',tmp_path): pass
