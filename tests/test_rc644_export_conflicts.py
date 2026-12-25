from pathlib import Path
import pytest
from vnvoice import pipeline
from test_rc162_document_production import fake_tts, write_wav


def test_same_destination_different_project_rejected_before_tts(tmp_path, fake_tts, monkeypatch):
    dest = tmp_path/'out.wav'
    def merge(inputs, output, **kwargs):
        with pytest.raises(RuntimeError, match='Đường dẫn xuất đang'):
            pipeline.synthesize_long('Khác nội dung', dest, project_name='other')
        write_wav(output)
    monkeypatch.setattr(pipeline, 'concat_audio', merge)
    pipeline.synthesize_long('Xin chào', dest)
    assert len(fake_tts) == 1
    assert dest.is_file()


@pytest.mark.parametrize('existing', [True, False])
def test_external_destination_change_preserved(tmp_path, fake_tts, monkeypatch, existing):
    dest = tmp_path/'out.wav'
    if existing: write_wav(dest)
    def merge(inputs, output, **kwargs):
        write_wav(output)
        dest.write_bytes(b'external edit')
    monkeypatch.setattr(pipeline, 'concat_audio', merge)
    with pytest.raises(RuntimeError, match='File đích đã thay đổi'):
        pipeline.synthesize_long('Xin chào', dest)
    assert dest.read_bytes() == b'external edit'
    monkeypatch.setattr(pipeline, 'concat_audio', lambda inputs, output, **kw: write_wav(output))
    pipeline.synthesize_long('Xin chào', dest)
    assert len(fake_tts) == 1
    assert pipeline._valid_wav(dest)


def test_checkpoint_conflict_releases_destination(tmp_path, fake_tts):
    from vnvoice.production_runtime import ProjectLock
    dest = tmp_path/'out.wav'
    pipeline.synthesize_long('Xin chào', dest)
    folder = next(pipeline.PROJECT_DIR.glob('*/chunk_*.wav')).parent
    lock = ProjectLock(folder/'.synthesis.lock'); lock.acquire()
    try:
        with pytest.raises(RuntimeError, match='Dự án đang chạy'):
            pipeline.synthesize_long('Xin chào', dest)
    finally: lock.release()
    pipeline.synthesize_long('Xin chào', dest)
    assert len(fake_tts) == 1


def test_lock_store_protected(tmp_path, fake_tts):
    with pytest.raises(ValueError, match='checkpoint'):
        pipeline.synthesize_long('Xin chào', pipeline.PROJECT_DIR/'.export-locks'/'out.wav')
    assert not fake_tts
