from concurrent.futures import ThreadPoolExecutor
from threading import Event
import os
import pytest
from vnvoice import resource_runtime as r, process_admission as a, gui_task_runtime as gui
from vnvoice.composer_resources import mark_completed, maintain_completed, MARKER


def test_background_budget_during_nonmodel_job(tmp_path, monkeypatch):
    monkeypatch.setattr(r, 'cpu_budget', lambda limit: limit)
    with ThreadPoolExecutor(1) as pool:
        assert pool.submit(r.background_cpu_budget).result() == 2
        with a.parent_admission(tmp_path):
            assert pool.submit(r.background_cpu_budget).result() == 1
        assert pool.submit(r.background_cpu_budget).result() == 2


def test_foreground_exception_resets(tmp_path):
    with pytest.raises(ValueError):
        with a.parent_admission(tmp_path):
            assert a.foreground_busy()
            raise ValueError()
    assert not a.foreground_busy()


def test_cancelled_admission_not_busy(tmp_path):
    token = Event(); token.set()
    with pytest.raises(InterruptedError):
        with a.parent_admission(tmp_path, cancel=token): pytest.fail('entered')
    assert not a.foreground_busy()


def test_critical_ram_without_history_reclaims(tmp_path, monkeypatch):
    calls=[]
    def plan():
        return dict(profile='balanced', cpu_threads=1 if not calls else 4, memory_tier='16GB', memory_at_start={'available':2**30 if not calls else 6*2**30})
    monkeypatch.setattr(gui,'resource_plan',plan)
    monkeypatch.setattr(r,'reclaim_for_forecast',lambda: calls.append(1) or True)
    with gui.gui_task_scope('new job',tmp_path):
        assert r._local.cpu_ceiling == 4
    assert calls == [1]


def test_unknown_ram_no_reclaim(tmp_path, monkeypatch):
    monkeypatch.setattr(gui,'resource_plan',lambda:dict(profile='balanced',cpu_threads=2,memory_tier='unknown',memory_at_start=None))
    monkeypatch.setattr(r,'reclaim_for_forecast',lambda:pytest.fail('unknown RAM'))
    with gui.gui_task_scope('new job',tmp_path): pass


def test_completed_links_accounting(tmp_path):
    work=tmp_path/'.vnvoice-compose-test'; work.mkdir(); mark_completed(work)
    (work/'result.mp4').write_bytes(b'12345'); os.link(work/'result.mp4',work/'cycle.mp4')
    marker_size=(work/MARKER).stat().st_size
    os.link(work/MARKER,tmp_path/'marker-copy')
    stats=maintain_completed(tmp_path,True)
    assert stats['bytes']==10+marker_size
    assert stats['freed']==5
    assert not work.exists()
    assert (tmp_path/'marker-copy').exists()
