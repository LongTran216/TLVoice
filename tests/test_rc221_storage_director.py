import os
import threading
import pytest
from vnvoice.storage_director import manage_storage, roots
from vnvoice.evidence_lock import evidence_lock


def files(tmp):
    project, speaker = tmp/'project', tmp/'speaker'
    r = roots(project, speaker)
    a = r['PCM']/('a'*64+'.zip')
    b = r['ASR evidence']/('b'*64)/'evidence.json'
    c = r['Sherpa embedding']/('c'*64)/'evidence.json'
    for i,p in enumerate((a,b,c)):
        p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(b'x'*10); os.utime(p,(100+i,100+i))
    return project,speaker,r,a,b,c


def test_inventory_and_global_oldest(tmp_path):
    p,s,r,a,b,c=files(tmp_path)
    other=r['ASR evidence']/('b'*64)/'primary.json'; other.write_text('keep')
    assert manage_storage(p,s)['total']==30
    result=manage_storage(p,s,limit_bytes=10)
    assert result['total']==10 and result['removed']==2
    assert not a.exists() and not b.exists() and c.exists() and other.exists()


def test_busy_stripe_preserved(tmp_path):
    p,s,r,a,b,c=files(tmp_path)
    with evidence_lock(r['PCM'],a.stem) as acquired:
        assert acquired
        result=manage_storage(p,s,limit_bytes=0)
        assert a.exists() and result['skipped']==1 and result['total']==10


def test_symlink_blocks_cleanup(tmp_path):
    p,s,r,a,b,c=files(tmp_path)
    target=tmp_path/'outside'; target.write_text('keep')
    b.unlink()
    try: b.symlink_to(target)
    except OSError: pytest.skip('symlinks unavailable')
    result=manage_storage(p,s,limit_bytes=0)
    assert result['errors'] and result['removed']==0 and a.exists() and target.read_text()=='keep'


def test_cancel_and_invalid_limit(tmp_path):
    p,s,r,a,b,c=files(tmp_path)
    cancel=threading.Event(); cancel.set()
    with pytest.raises(InterruptedError): manage_storage(p,s,limit_bytes=0,cancel=cancel)
    with pytest.raises(ValueError): manage_storage(p,s,limit_bytes=-1)
    assert all(x.exists() for x in (a,b,c))
