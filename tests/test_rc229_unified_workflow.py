import json
import threading
from contextlib import contextmanager
import pytest
from vnvoice.job_manager import JobStore
from vnvoice.task_runtime import TaskRunner
from vnvoice.batch_production import create_batch, run_batch
from vnvoice.autonomous import Production


def test_history_single_read_and_does_not_wait_for_writer(tmp_path, monkeypatch):
    store = JobStore(tmp_path/'jobs.db')
    other = JobStore(store.path)
    ids = [store.create('test', {'i': i}) for i in range(20)]
    calls = []
    original = other._db
    @contextmanager
    def counted(**kw):
        calls.append(kw)
        with original(**kw) as db:
            yield db
    monkeypatch.setattr(other, '_db', counted)
    with store._db() as db:
        db.execute('UPDATE studio_jobs SET progress=.5 WHERE id=?', (ids[0],))
        rows = other.list()
        assert len(rows) == 20
        assert all(row['progress'] == 0 for row in rows)
        assert calls == [{'write': False}]
        assert other.resumable() == []
        assert calls == [{'write': False}, {'write': False}]


def test_stale_owner_cannot_publish(tmp_path):
    store = JobStore(tmp_path/'jobs.db')
    jid = store.create('test', {})
    old = store.claim(jid, start=True)
    store.checkpoint(jid, {'part': 1}, .2, owner=old)
    store.transition(jid, 'interrupted', owner=old)
    new = store.claim(jid, start=True)
    with pytest.raises(ValueError, match='ownership'):
        store.checkpoint(jid, {'wrong': 1}, .9, owner=old)
    with pytest.raises(ValueError, match='ownership'):
        store.transition(jid, 'failed', owner=old)
    assert store.get(jid)['checkpoint'] == {'part': 1}
    store.transition(jid, 'finalizing', owner=new)
    assert store.request_cancel(jid)['state'] == 'finalizing'
    store.transition(jid, 'completed', owner=new)
    assert store.request_cancel(jid)['progress'] == 1


def test_cross_instance_cancel_at_finalization(tmp_path, monkeypatch):
    runner = TaskRunner(tmp_path/'jobs.db')
    other = JobStore(runner.store.path)
    runner.register('demo', lambda ctx, *args: ctx.checkpoint({'part': 1}, 1, 2))
    jid = runner.submit('demo', {})
    original = runner.store.transition
    def transition(job, target, **kw):
        if target == 'finalizing':
            other.request_cancel(job)
        return original(job, target, **kw)
    monkeypatch.setattr(runner.store, 'transition', transition)
    runner.run(jid)
    row = other.get(jid)
    assert row['state'] == 'cancelled' and row['checkpoint'] == {'part': 1}


def test_batch_interruption_stops_without_event_and_resumes(tmp_path):
    sources = [tmp_path/f'{i}.mp4' for i in range(3)]
    for p in sources: p.write_bytes(b'source')
    queue = tmp_path/'queue.json'
    create_batch(queue, [Production(str(p), str(tmp_path), dub=False) for p in sources])
    calls = []
    def interrupt(c, **kw):
        calls.append(c.source)
        if c.source == str(sources[1]): raise InterruptedError('interrupted')
        return c.source
    result = run_batch(queue, runner=interrupt)
    assert calls == list(map(str, sources[:2]))
    assert result['paused'] == 1 and result['queued'] == 1
    assert json.loads(queue.read_text())['jobs'][1]['pause_reason'] == 'interrupted'
    calls.clear()
    def resume(c, **kw):
        calls.append(c.source)
        return c.source
    assert run_batch(queue, runner=resume)['completed'] == 3
    assert calls == list(map(str, sources[1:]))
