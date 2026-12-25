from pathlib import Path
from types import SimpleNamespace
import stat
import pytest
from vnvoice.cache_eviction import linked, fingerprint, safe_evict
from vnvoice.evidence_lock import evidence_lock
from vnvoice.storage_director import manage_storage
from vnvoice import book_worker
from vnvoice.tts_memory import TTSMemoryPause


def test_reparse_point_python311(monkeypatch,tmp_path):
    root=tmp_path/'junction'; root.mkdir(); leaf=root/'cache'; leaf.write_text('keep')
    original=Path.lstat
    def fake(self,*a,**kw):
        if self==root:
            return SimpleNamespace(st_mode=stat.S_IFDIR, st_file_attributes=1024)
        return original(self,*a,**kw)
    monkeypatch.setattr(Path,'lstat',fake)
    assert linked(leaf)
    assert not safe_evict(root,leaf,fingerprint(leaf))
    with evidence_lock(root,'aa'*32) as acquired:
        assert not acquired
    assert leaf.read_text()=='keep'
    assert not (root/'.locks').exists()


def test_ancestor_symlink(tmp_path):
    real=tmp_path/'real'; real.mkdir(); (real/'cache').mkdir()
    leaf=real/'cache'/'file'; leaf.write_text('keep')
    alias=tmp_path/'alias'
    try: alias.symlink_to(real,target_is_directory=True)
    except OSError: pytest.skip('symlinks unavailable')
    root=alias/'cache'; path=root/'file'
    assert not safe_evict(root,path,fingerprint(path))
    with evidence_lock(root,'aa'*32) as acquired:
        assert not acquired
    assert leaf.exists()


def test_boolean_quota_rejected(tmp_path):
    with pytest.raises(ValueError): manage_storage(tmp_path,tmp_path/'speaker',limit_bytes=False)


def test_missing_source_never_replayed(monkeypatch,tmp_path):
    calls=[]
    def pause(*a,**kw):
        calls.append(kw); raise TTSMemoryPause('low')
    monkeypatch.setattr(book_worker,'_run_isolated_once',pause)
    with pytest.raises(TTSMemoryPause):
        book_worker.run_isolated_audiobook(tmp_path/'missing',tmp_path/'out',auto_resume=True)
    assert len(calls)==1 and not calls[0].get('growth_guard')


def test_cancel_after_resume_validation(monkeypatch,tmp_path):
    from threading import Event
    from vnvoice.pipeline import Cancelled
    source=tmp_path/'book.txt'; source.write_text('book'); cancel=Event(); calls=[]
    def pause(*a,**kw):
        calls.append(kw); raise TTSMemoryPause('low')
    def voice(_):
        if calls: cancel.set()
        return None
    monkeypatch.setattr(book_worker,'_run_isolated_once',pause)
    monkeypatch.setattr('vnvoice.db.get_voice',voice)
    monkeypatch.setattr('vnvoice.resource_runtime.memory_snapshot',lambda:{'available':4*2**30})
    monkeypatch.setattr(cancel,'wait',lambda _:False)
    with pytest.raises(Cancelled):
        book_worker.run_isolated_audiobook(source,tmp_path/'out',auto_resume=True,cancel=cancel)
    assert len(calls)==1
