import threading
from pathlib import Path
import pytest
from vnvoice import pipeline
from vnvoice.production_runtime import ProjectLock
from test_rc162_document_production import fake_tts, write_wav


def test_copy_validates_only_staging(tmp_path):
    source=tmp_path/'base.wav'; target=tmp_path/'edit.wav'; write_wav(source)
    calls=[]
    def validate(p):
        calls.append(p)
        return pipeline._valid_wav(p)
    assert pipeline._reuse_original_chunk(source,target,validate)
    assert calls == [target.with_suffix('.reuse.wav')]
    assert source.read_bytes()==target.read_bytes()


def test_busy_original_is_cache_miss(tmp_path):
    source=tmp_path/'base.wav'; target=tmp_path/'edit.wav'; write_wav(source)
    lock=ProjectLock(tmp_path/'.synthesis.lock'); lock.acquire()
    try:
        assert not pipeline._reuse_original_chunk(source,target,pipeline._valid_wav)
        assert not target.exists()
    finally: lock.release()


def test_changed_source_is_not_reused(tmp_path):
    source=tmp_path/'base.wav'; target=tmp_path/'edit.wav'; write_wav(source)
    def validate(p):
        source.write_bytes(b'changed')
        return True
    assert not pipeline._reuse_original_chunk(source,target,validate)
    assert not target.exists() and not target.with_suffix('.reuse.wav').exists()


def test_cancel_cleans_stage_and_releases_lock(tmp_path):
    source=tmp_path/'base.wav'; target=tmp_path/'edit.wav'; write_wav(source)
    event=threading.Event(); event.set()
    with pytest.raises(pipeline.Cancelled):
        pipeline._reuse_original_chunk(source,target,pipeline._valid_wav,event)
    assert not target.with_suffix('.reuse.wav').exists()
    lock=ProjectLock(tmp_path/'.synthesis.lock'); lock.acquire(); lock.release()


def test_export_cannot_overwrite_shared_cache(tmp_path,fake_tts):
    dest=pipeline.PROJECT_DIR/'.narration-content-v2'/'sample.wav'
    dest.parent.mkdir(parents=True); write_wav(dest); old=dest.read_bytes()
    with pytest.raises(ValueError,match='checkpoint'):
        pipeline.synthesize_long('Xin chào',dest)
    assert dest.read_bytes()==old and not fake_tts
