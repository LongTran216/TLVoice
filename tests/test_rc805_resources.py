from collections import namedtuple
import os
import pytest
from vnvoice import composer_resources as r
from vnvoice.composer_cache_manager import maintain_cache


def test_disk_guard(tmp_path,monkeypatch):
    usage=namedtuple('usage','total used free')
    monkeypatch.setattr(r.shutil,'disk_usage',lambda p:usage(100,50,r.RESERVE+100))
    assert r.require_space(tmp_path,100)==r.RESERVE+100
    with pytest.raises(RuntimeError,match='Không đủ'): r.require_space(tmp_path,101)
    assert r.mux_budget(10,1000,2,96)==137500


def test_completed_cleanup(tmp_path):
    work=tmp_path/'.vnvoice-compose-abandoned'; work.mkdir()
    (work/'result.mp4').write_bytes(b'123'); r.mark_completed(work)
    partial=tmp_path/'.vnvoice-compose-partial'; partial.mkdir(); (partial/'result.mp4').write_bytes(b'123')
    out=tmp_path/'output.mp4'; os.link(work/'result.mp4',out)
    with r.workspace(tmp_path) as active:
        r.mark_completed(active)
        stats=maintain_cache(tmp_path,True)['completed-workspaces']
        assert stats['skipped'] and active.exists()
    assert not work.exists() and partial.exists() and out.read_bytes()==b'123'
    assert stats['freed']<stats['bytes']


def test_unknown_file_preserved(tmp_path):
    work=tmp_path/'.vnvoice-compose-abandoned'; work.mkdir(); r.mark_completed(work)
    (work/'personal.txt').write_text('keep')
    assert maintain_cache(tmp_path,True)['completed-workspaces']['skipped']
    assert (work/'personal.txt').read_text()=='keep'
