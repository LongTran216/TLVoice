import pytest
from vnvoice.job_manager import JobStore

def test_live_owner_not_recovered(tmp_path):
    path=tmp_path/'jobs.db'
    s=JobStore(path); j=s.create('tts',{})
    token=s.claim(j); s.transition(j,'running'); s.checkpoint(j,{'part':1},.3)
    other=JobStore(path)
    assert other.get(j)['state']=='running'
    assert other.heartbeat(j,token)
    assert not other.heartbeat(j,'wrong')
    with pytest.raises(ValueError): other.claim(j)

def test_dead_owner_recovered(tmp_path):
    path=tmp_path/'jobs.db'; s=JobStore(path); j=s.create('ocr',{})
    s.claim(j); s.transition(j,'running'); s.checkpoint(j,{'part':2},.4)
    with s._db() as db: db.execute('UPDATE studio_jobs SET owner_started=-1 WHERE id=?',(j,))
    other=JobStore(path)
    assert other.get(j)['state']=='interrupted'
    assert other.get(j)['checkpoint']=={'part':2}
    other.claim(j)
