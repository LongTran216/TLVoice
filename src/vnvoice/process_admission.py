"""Shared task slot plus a separate supervised Python-worker slot.

Lock order: parent execution -> worker probe -> local model -> cache/project
locks. A delegated child only takes the worker slot, not its parent's slot.
An orphan worker therefore prevents a new parent from starting until it exits.
Locks are OS-owned and never deleted. Tickets carry no task data or API keys.
Scope: processes sharing one VNVoice DATA_DIR; not a security sandbox.
"""
from contextlib import contextmanager
import json
import os
from pathlib import Path
from threading import Event, Thread, local, Lock
import time
import uuid

_local = local()
_foreground_lock = Lock()
_foreground_count = 0


def foreground_busy():
    """Process-local foreground demand, including waiting parent jobs."""
    with _foreground_lock:
        return _foreground_count > 0


@contextmanager
def _foreground():
    global _foreground_count
    with _foreground_lock:
        _foreground_count += 1
    try:
        yield
    finally:
        with _foreground_lock:
            _foreground_count -= 1



class AdmissionBusy(RuntimeError):
    pass


def _check(cancel):
    if cancel is not None and cancel.is_set():
        raise InterruptedError('Đã hủy khi chờ tài nguyên AI')


def _acquire(lock, deadline, cancel, notify):
    while True:
        _check(cancel)
        try:
            lock.acquire()
            try:
                _check(cancel)
            except BaseException:
                lock.release()
                raise
            return
        except RuntimeError as exc:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise AdmissionBusy('Tác vụ khác đang giữ tài nguyên; hãy thử lại.') from exc
            notify()
            interval = min(.1, remaining)
            if cancel is None:
                time.sleep(interval)
            else:
                cancel.wait(interval)


@contextmanager
def parent_admission(root, *, cancel=None, wait_seconds=0., on_wait=None):
    from .production_runtime import ProjectLock
    if getattr(_local, 'lease', None) is not None:
        raise AdmissionBusy('Đã có tác vụ giữ tài nguyên trong luồng này.')
    root = Path(root).resolve()
    root.mkdir(parents=True, exist_ok=True)
    parent = ProjectLock(root/'gui_execution.lock')
    probe = ProjectLock(root/'worker_execution.lock')
    deadline = time.monotonic() + max(0., float(wait_seconds))
    notified = False
    def notify():
        nonlocal notified
        if not notified and on_wait is not None:
            on_wait('Đang chờ tài nguyên từ tác vụ hoặc worker khác · sẽ tự tiếp tục')
        notified = True
    _check(cancel)
    # Announce demand before waiting on the OS slot: background previews
    # should not compete with another process's foreground work.
    with _foreground():
        try:
            _acquire(parent, deadline, cancel, notify)
            try:
                _acquire(probe, deadline, cancel, notify)
            finally:
                probe.release()
            _check(cancel)
            owner = root/'worker_owner.json'
            owner.unlink(missing_ok=True)
            _local.lease = {'role': 'parent', 'root': root, 'ticket': None}
            try:
                yield
            finally:
                _local.lease = None
                owner.unlink(missing_ok=True)
        finally:
            parent.release()


@contextmanager
def model_admission(*, cancel=None):
    # Existing parent GUI/API job or a validated delegated worker owns admission.
    _check(cancel)
    if getattr(_local, 'lease', None) is not None:
        yield
        return
    from .config import DATA_DIR
    with parent_admission(DATA_DIR, cancel=cancel, wait_seconds=120.):
        yield


def worker_ticket():
    lease = getattr(_local, 'lease', None)
    if not lease or lease['role'] != 'parent':
        raise RuntimeError('Worker phải được khởi động từ tác vụ đã giữ tài nguyên.')
    if lease['ticket'] is None:
        import psutil
        ticket = {'root': str(lease['root']), 'pid': os.getpid(),
                  'start': psutil.Process().create_time(), 'nonce': uuid.uuid4().hex}
        from .video_ocr import atomic_json
        atomic_json(lease['root']/'worker_owner.json', ticket)
        lease['ticket'] = ticket
    return dict(lease['ticket'])


def _parent_alive(ticket, root):
    try:
        import psutil
        if not isinstance(ticket, dict) or Path(ticket['root']).resolve() != root:
            return False
        if type(ticket['pid']) is not int or ticket['pid'] < 1 or ticket['pid'] == os.getpid():
            return False
        parent = psutil.Process(ticket['pid'])
        return (parent.is_running() and parent.status() != psutil.STATUS_ZOMBIE and
                parent.create_time() == ticket['start'] and
                json.loads((root/'worker_owner.json').read_text(encoding='utf-8')) == ticket)
    except Exception:
        return False


@contextmanager
def child_admission(ticket, *, cancel=None):
    from .config import DATA_DIR
    from .production_runtime import ProjectLock
    if ticket is None:
        # Legacy explicit worker invocation is an independent parent job.
        with parent_admission(DATA_DIR, cancel=cancel, wait_seconds=120.):
            yield
        return
    if getattr(_local, 'lease', None) is not None:
        raise AdmissionBusy('Luồng này đã giữ tài nguyên; không thể nhận vé worker lồng nhau.')
    root = DATA_DIR.resolve()
    lock = ProjectLock(root/'worker_execution.lock')
    stop = Event()
    watcher = None
    try:
        _acquire(lock, time.monotonic()+120, cancel, lambda: None)
        if not _parent_alive(ticket, root):
            raise RuntimeError('Phiên worker không còn khớp tác vụ cha; từ chối nạp model.')
        _check(cancel)
        _local.lease = {'role': 'child', 'root': root, 'ticket': ticket}
        def watch():
            failures = 0
            while not stop.wait(.5):
                failures = 0 if _parent_alive(ticket, root) else failures+1
                if failures >= 2:
                    # Only the dedicated worker process exits, never the GUI.
                    os._exit(2)
        watcher = Thread(target=watch, daemon=True, name='model-parent-watchdog')
        watcher.start()
        with _foreground():
            yield
    finally:
        stop.set()
        if watcher is not None:
            watcher.join()
        _local.lease = None
        lock.release()
