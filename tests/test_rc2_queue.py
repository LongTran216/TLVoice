"""Exercise actual queue methods without importing Qt or starting models."""
import ast
import time
from pathlib import Path
from threading import Event
from types import SimpleNamespace

SOURCE = Path(__file__).parents[1] / 'src/vnvoice/main.py'

def harness():
    tree = ast.parse(SOURCE.read_text(encoding="utf-8"))
    cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'MainWindow')
    names = {'enqueue','_run_async','_start_next','_on_thread_stopped','_on_worker_finished','_on_worker_failed','_sync_speaker_controls'}
    methods = [n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name in names]
    for n in methods: n.decorator_list = []
    pending=[]
    env={'__package__':'vnvoice','time':time,'QTimer':SimpleNamespace(singleShot=lambda delay,fn:pending.append(fn))}
    exec(compile(ast.fix_missing_locations(ast.Module(body=methods,type_ignores=[])),str(SOURCE),'exec'),env)
    obj=SimpleNamespace(queue=[],_queue_active=False,thread=None,worker=None,cancel_event=Event(),queue_label=SimpleNamespace(setText=lambda s:None))
    for name in names: setattr(obj,name,env[name].__get__(obj))
    calls=[]
    obj._launch_worker=lambda fn,*a,success=None,**kw:calls.append(fn(*a,**kw))
    obj._task_failed=lambda error:calls.append(error)
    return obj,calls,pending

def test_direct_tasks_share_fifo():
    obj,calls,pending=harness()
    obj._run_async(lambda:1)
    obj._run_async(lambda:2)
    assert obj._queue_active and calls==[1] and len(obj.queue)==1
    obj._on_thread_stopped(); pending.pop(0)()
    assert calls==[1,2] and obj._queue_active

def test_cancel_reset_only_on_next_start():
    obj,calls,pending=harness()
    obj._run_async(lambda:1); obj.cancel_event.set()
    obj._run_async(lambda:2)
    assert obj.cancel_event.is_set()
    obj._on_thread_stopped(); pending.pop(0)()
    assert not obj.cancel_event.is_set()

def test_launch_failure_does_not_lock_queue():
    obj,calls,pending=harness()
    def fail(*a,**kw): raise ValueError('failure')
    obj._launch_worker=fail
    obj._run_async(lambda:1)
    assert calls==['failure'] and not obj._queue_active

def test_result_uses_current_callback_synchronously():
    obj,calls,pending=harness()
    obj._success_callback=object()
    obj._task_done=lambda result,callback:calls.append((result,callback))
    obj._on_worker_finished(7)
    assert calls==[(7,obj._success_callback)]
