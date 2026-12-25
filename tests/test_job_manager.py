import pytest
from vnvoice.job_manager import JobStore

def test_lifecycle_and_recovery(tmp_path):
    path = tmp_path / 'jobs.db'
    store = JobStore(path)
    jid = store.create('tts', {'text': 'Xin chào'})
    assert store.get(jid)['state'] == 'queued'
    store.transition(jid, 'validating')
    store.transition(jid, 'running')
    store.checkpoint(jid, {'chunk': 3}, .5)
    assert JobStore(path).get(jid)['state'] == 'interrupted'
    store = JobStore(path)
    store.transition(jid, 'queued')
    store.transition(jid, 'validating')
    store.transition(jid, 'running')
    store.transition(jid, 'finalizing')
    store.transition(jid, 'completed')
    assert store.get(jid)['checkpoint'] == {'chunk': 3}
    with pytest.raises(ValueError):
        store.transition(jid, 'running')

def test_retry_and_invalid_checkpoint(tmp_path):
    store = JobStore(tmp_path / 'jobs.db')
    jid = store.create('video', {})
    with pytest.raises(ValueError):
        store.checkpoint(jid, {}, .2)
    store.transition(jid, 'validating')
    store.transition(jid, 'failed', error='no ffmpeg')
    store.transition(jid, 'retrying')
    assert store.get(jid)['attempts'] == 1
