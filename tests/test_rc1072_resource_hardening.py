from threading import Event
import pytest
from vnvoice import resource_runtime as r, process_admission as a
from vnvoice.resource_forecast import ResourceHistory

@pytest.mark.parametrize('snapshot', [{}, {'available': None}, {'available': True}, {'available': -1}])
def test_invalid_optional_memory_does_not_crash(snapshot):
    assert r.cpu_budget(snapshot=snapshot) == r.cpu_budget(snapshot=None)

def test_cancel_after_os_lock_acquisition_releases_lock():
    token = Event()
    class Lock:
        held = False
        def acquire(self):
            self.held = True
            token.set()
        def release(self): self.held = False
    lock = Lock()
    with pytest.raises(InterruptedError):
        a._acquire(lock, 0, token, lambda: None)
    assert not lock.held

def test_cancel_after_local_lock_acquisition(monkeypatch):
    token = Event()
    class Lock:
        held = False
        def acquire(self, **kw):
            self.held = True
            token.set()
            return True
        def release(self): self.held = False
    lock = Lock()
    monkeypatch.setattr(r, 'MODEL_LOCK', lock)
    before = r.resource_status()
    with pytest.raises(InterruptedError):
        with r._local_model_scope(cancel=token): pytest.fail('entered')
    assert not lock.held
    after = r.resource_status()
    for key in ('admissions', 'active_model_scopes', 'waiting_model_scopes'):
        assert before[key] == after[key]

def test_boolean_history_schema_rejected(tmp_path):
    p = tmp_path/'history.json'
    p.write_text('{"schema":true,"tasks":{"x":[]}}')
    assert ResourceHistory(p).data == {}
