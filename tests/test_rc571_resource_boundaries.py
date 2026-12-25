import pytest
from contextlib import contextmanager
from vnvoice import resource_runtime as r, region_model_cache, rapid_model_cache
from vnvoice import gui_task_runtime as gui, cache_telemetry

@pytest.mark.parametrize('cache', [region_model_cache, rapid_model_cache])
def test_forced_eviction_needs_no_memory_probe(monkeypatch, cache):
    cache.release()
    monkeypatch.setattr(cache, '_entry', ('key', object(), 0))
    monkeypatch.setattr(cache, 'memory_snapshot', lambda: pytest.fail('unnecessary telemetry'))
    cache.reclaim(force=True)
    assert not cache.status()['cached']


def test_forecast_no_idle_models_no_second_plan(monkeypatch):
    for cache in (region_model_cache, rapid_model_cache):
        monkeypatch.setattr(cache, '_entry', None)
        monkeypatch.setattr(cache, 'release', lambda: pytest.fail('empty cache'))
    monkeypatch.setattr(r, '_has_loaded_tts', lambda: False)
    assert r.reclaim_for_forecast() is False


def test_forecast_reclaims_only_populated_cache(monkeypatch):
    monkeypatch.setattr(region_model_cache, '_entry', ('key', object(), 0))
    monkeypatch.setattr(rapid_model_cache, '_entry', None)
    monkeypatch.setattr(rapid_model_cache, 'release', lambda: pytest.fail('empty cache'))
    monkeypatch.setattr(r, '_has_loaded_tts', lambda: False)
    assert r.reclaim_for_forecast() is True
    assert not region_model_cache.status()['cached']


def test_waiting_job_excludes_previous_task_cache_metrics(tmp_path, monkeypatch):
    reports = []
    @contextmanager
    def admission(*a, **k):
        cache_telemetry.record('pcm', 'hit')
        yield
    monkeypatch.setattr(gui, 'parent_admission', admission)
    monkeypatch.setattr(gui, 'execution_report', lambda *a, **k: reports.append(k['telemetry']))
    with gui.gui_task_scope('test', tmp_path):
        cache_telemetry.record('pcm', 'miss')
    assert reports[0]['process_cache_delta']['pcm']['hit'] == 0
    assert reports[0]['process_cache_delta']['pcm']['miss'] == 1


def test_blocked_job_has_no_attributed_cache_work(tmp_path, monkeypatch):
    reports = []
    @contextmanager
    def admission(*a, **k):
        cache_telemetry.record('pcm', 'hit')
        raise gui.AdmissionBusy('busy')
        yield
    monkeypatch.setattr(gui, 'parent_admission', admission)
    monkeypatch.setattr(gui, 'execution_report', lambda *a, **k: reports.append(k['telemetry']))
    with pytest.raises(gui.TaskBusy):
        with gui.gui_task_scope('test', tmp_path): pytest.fail('unexpected admission')
    assert reports[0]['process_cache_delta'] == {}
    assert reports[0]['process_resource_delta'] == {}
