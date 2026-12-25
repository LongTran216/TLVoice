from threading import Event
from pathlib import Path
import ast
import pytest
from vnvoice.task_dashboard import TaskSnapshotWorker
from vnvoice.recognition_presets import recognition_preset


def test_dashboard_nonblocking_and_stale():
    entered, release = Event(), Event()
    def collector(path, active):
        entered.set()
        assert release.wait(3)
        return path, active
    worker = TaskSnapshotWorker(collector)
    assert worker.start(('old', False)) and entered.wait(2)
    assert worker.poll(('old', False)) is None
    assert not worker.start(('new', True))
    release.set()
    worker.worker.pending[2].result(3)
    assert worker.poll(('new', True)) is None
    assert worker.start(('new', True))
    worker.worker.pending[2].result(3)
    assert worker.poll(('new', True)) == ('new', True)


def test_dashboard_failure_can_retry():
    def collector(*args): raise OSError('locked')
    worker = TaskSnapshotWorker(collector)
    key = ('x', False)
    assert worker.start(key)
    with pytest.raises(OSError): worker.worker.pending[2].result(3)
    with pytest.raises(OSError): worker.poll(key)
    assert worker.start(key)
    with pytest.raises(OSError): worker.worker.pending[2].result(3)
    with pytest.raises(OSError): worker.poll(key)


@pytest.mark.parametrize('available,expected', [({'medium','large-v3'},'medium'), ({'small','large-v3-turbo'},'small'), ({'large-v3-turbo'},'large-v3-turbo'), (set(),None)])
def test_cpu_preset(available,expected):
    def no_independent(*args): pytest.fail('CPU preset must not inspect independent verifier')
    p = recognition_preset('cpu', lambda name: {'ready':name in available}, no_independent)
    if expected is None: assert p is None
    else:
        assert p['model']==expected and p['language'] is None
        assert p['mode']=='adaptive' and p['alignment']=='balanced' and not p['independent']


def test_precision_preset():
    p=recognition_preset('precision',lambda name:{'ready':True},lambda name:{'ready':True})
    assert p['model']=='large-v3' and p['language'] is None and p['independent']


def test_invalid_preset():
    with pytest.raises(ValueError): recognition_preset('invalid',None,None)


def test_gui_refresh_does_not_probe_resources_or_database():
    src=Path('src/vnvoice/main.py').read_text()
    node=next(n for n in ast.walk(ast.parse(src)) if isinstance(n,ast.FunctionDef) and n.name=='_refresh_tasks')
    names={n.id for n in ast.walk(node) if isinstance(n,ast.Name)}
    assert not names.intersection({'list_jobs','memory_snapshot','disk_snapshot','cpu_budget','psutil'})
    assert 'TaskSnapshotWorker' in names


def test_elapsed_only_measured():
    from vnvoice.task_dashboard import elapsed_label
    assert elapsed_label(10,None,75)=='Khởi tạo/chờ 01:05'
    assert elapsed_label(10,70,75)=='Đã xử lý 00:05'
    assert elapsed_label(10,70,3735)=='Đã xử lý 1:01:05'


def test_collect_snapshot(tmp_path, monkeypatch):
    from vnvoice import task_dashboard, resource_runtime
    monkeypatch.setattr(resource_runtime,'memory_snapshot',lambda: {'available': 6*2**30,'total':16*2**30,'rss':2**30})
    monkeypatch.setattr(resource_runtime,'cpu_budget',lambda **kw:4)
    monkeypatch.setattr(resource_runtime,'disk_snapshot',lambda path: {'free':20*2**30})
    monkeypatch.setattr(resource_runtime,'resource_warnings',lambda *args:['test warning'])
    monkeypatch.setattr(task_dashboard,'list_jobs',lambda limit:[{'kind':'test','limit':limit}])
    short,full,warnings,rows=task_dashboard.collect_task_snapshot(tmp_path,False)
    assert '6.0 GiB' in short and '20.0 GiB' in full
    assert warnings==['test warning'] and rows==[{'kind':'test','limit':60}]
