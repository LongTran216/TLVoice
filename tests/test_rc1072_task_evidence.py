import errno
from threading import Event
from vnvoice.job_manager import JobStore
from vnvoice.task_supervisor import TaskSupervisor
from vnvoice import evidence_lock as locks


def test_cancel_during_final_checkpoint(tmp_path, monkeypatch):
    store = JobStore(tmp_path / 'jobs.db')
    supervisor = TaskSupervisor(store)
    entered, release = Event(), Event()
    original = store.checkpoint
    def checkpoint(*args, **kwargs):
        original(*args, **kwargs)
        entered.set()
        assert release.wait(5)
    monkeypatch.setattr(store, 'checkpoint', checkpoint)
    jid = supervisor.submit('test', {}, lambda ctx, payload: 1, lambda *args: True)
    try:
        assert entered.wait(5)
        assert supervisor.cancel(jid)
    finally:
        release.set()
    assert supervisor.wait(jid, 5)['state'] == 'interrupted'
    assert supervisor.cancel(jid) is False


def test_cache_contention_timeout_bypasses(tmp_path, monkeypatch):
    class Busy:
        def __init__(self, path): pass
        def acquire(self):
            raise RuntimeError('busy') from OSError(errno.EAGAIN, 'busy')
        def release(self):
            raise AssertionError('not acquired')
    monkeypatch.setattr(locks, 'ProjectLock', Busy)
    with locks.evidence_lock(tmp_path, 'ab'*32, timeout=0) as acquired:
        assert acquired is False
