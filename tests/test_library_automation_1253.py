import sqlite3
import pytest
from vnvoice.job_manager import JobStore
from vnvoice import voice_storage


def test_library_plan_readonly_and_missing_directory(tmp_path, monkeypatch):
    db_path = tmp_path / 'voices.db'
    with sqlite3.connect(db_path) as db:
        db.execute('CREATE TABLE voices (id INTEGER PRIMARY KEY, name TEXT, reference_path TEXT)')
        db.execute('INSERT INTO voices VALUES (1,?,?)', ('lost', str(tmp_path / 'lost.wav')))
    def connect():
        db = sqlite3.connect(db_path)
        db.row_factory = sqlite3.Row
        return db
    monkeypatch.setattr(voice_storage, 'connect', connect)
    (tmp_path / 'new.wav').write_bytes(b'RIFF')
    result = voice_storage.plan_voice_library_sync(tmp_path, remove_missing=True)
    assert result['remove'] == ['lost']
    assert result['add'] == ['new']
    with connect() as db:
        assert db.execute('SELECT COUNT(*) FROM voices').fetchone()[0] == 1
    with pytest.raises(FileNotFoundError):
        voice_storage.plan_voice_library_sync(tmp_path / 'unavailable')


def test_job_resumable_and_cancel(tmp_path):
    store = JobStore(tmp_path / 'jobs.db')
    a = store.create('tts', {})
    b = store.create('video', {})
    store.transition(a, 'validating')
    store.transition(a, 'running')
    store.transition(a, 'failed', error='bad input')
    assert a in [job['id'] for job in store.resumable()]
    assert store.request_cancel(a)['state'] == 'cancelled'
    assert store.request_cancel(b)['state'] == 'cancelled'
    with pytest.raises(KeyError):
        store.request_cancel(store.create('test', {}) + 'missing')
