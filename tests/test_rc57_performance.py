from vnvoice.performance_monitor import PerformanceMonitor
from vnvoice.gui_task_runtime import gui_task_scope
from vnvoice.quality_center import recent

def test_monitor_lifecycle():
    monitor = PerformanceMonitor(.01)
    monitor.start()
    data = monitor.finish()
    assert not monitor.thread.is_alive()
    assert data['sample_count'] >= 0
    if data['sample_count']:
        assert data['sampled_peak_tree_rss_bytes'] > 0
        assert data['sampled_min_available_ram_bytes'] >= 0

def test_gui_performance_evidence(tmp_path):
    with gui_task_scope('test', tmp_path): pass
    report = recent(tmp_path/'projects'/'quality_reports')[0]
    assert report['status'] == 'completed'
    assert report['metrics']['elapsed_seconds'] >= 0
    assert 'sampled_peak_tree_rss_bytes' in report['metrics']


def test_cpu_budget_reuses_sample(monkeypatch):
    from vnvoice import resource_runtime as rr
    def unexpected(): raise AssertionError('duplicate sampling')
    monkeypatch.setattr(rr, 'memory_snapshot', unexpected)
    assert rr.cpu_budget(snapshot={'available': 1<<30}) == 1
    assert rr.cpu_budget(snapshot={'available': 3<<30}) <= 2
    assert rr.cpu_budget(snapshot=None) >= 1
