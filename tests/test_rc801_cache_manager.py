from threading import Event
import pytest
from vnvoice.composer_cache_manager import maintain_cache, cache_lock, GROUPS
from vnvoice import composer_cycle_cache as cache


def test_scoped_clear(tmp_path):
    key='a'*64
    for name,exts in GROUPS.items():
        root=tmp_path/name; root.mkdir()
        for ext in exts: (root/(key+ext)).write_bytes(b'123')
        (root/'personal.mp4').write_bytes(b'keep')
    (tmp_path/'output.mp4').write_bytes(b'keep')
    work=tmp_path/'.vnvoice-compose-active'; work.mkdir(); (work/'result.mp4').write_bytes(b'keep')
    stats=maintain_cache(tmp_path)
    assert sum(v['bytes'] for v in stats.values())==3*sum(map(len,GROUPS.values()))
    cleared=maintain_cache(tmp_path,True)
    assert sum(v['freed'] for v in cleared.values())==3*sum(map(len,GROUPS.values()))
    assert (tmp_path/'output.mp4').exists() and (work/'result.mp4').exists()
    assert all((tmp_path/name/'personal.mp4').exists() for name in GROUPS)


def test_busy_cache_skipped(tmp_path):
    root=tmp_path/'.vnvoice-cycle-cache'; key='b'*64
    source=tmp_path/'source'; source.write_bytes(b'abc')
    cache.store(root,key,source,lambda:None)
    with cache_lock(root):
        assert maintain_cache(tmp_path,True)[root.name]['skipped']
        assert not cache.restore(root,key,tmp_path/'copy',lambda:None)
    assert cache.restore(root,key,tmp_path/'copy',lambda:None)


def test_cancel(tmp_path):
    root=tmp_path/'.vnvoice-cycle-cache'; root.mkdir(); p=root/('c'*64+'.mp4'); p.write_bytes(b'x')
    event=Event(); event.set()
    with pytest.raises(InterruptedError): maintain_cache(tmp_path,True,cancel=event)
    assert p.exists()


def test_redirect(tmp_path):
    outside=tmp_path/'outside'; outside.mkdir(); p=outside/('d'*64+'.mp4'); p.write_bytes(b'x')
    root=tmp_path/'.vnvoice-cycle-cache'
    try: root.symlink_to(outside,target_is_directory=True)
    except OSError: pytest.skip('symlink unavailable')
    assert maintain_cache(tmp_path,True)[root.name]['skipped']
    assert p.exists()
