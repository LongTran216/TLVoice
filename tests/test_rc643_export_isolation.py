from pathlib import Path
import pytest
from vnvoice import pipeline
from test_rc162_document_production import fake_tts, write_wav


def test_export_cannot_overwrite_checkpoint(tmp_path, fake_tts):
    pipeline.synthesize_long('Xin chào', tmp_path/'out.wav')
    chunk = next(pipeline.PROJECT_DIR.glob('*/chunk_*.wav'))
    before = chunk.read_bytes()
    with pytest.raises(ValueError, match='checkpoint'):
        pipeline.synthesize_long('Xin chào', chunk)
    assert chunk.read_bytes() == before
    assert len(fake_tts) == 1


def test_export_cannot_overwrite_reference(tmp_path, fake_tts):
    ref = tmp_path/'voice.wav'; write_wav(ref)
    before = ref.read_bytes()
    with pytest.raises(ValueError, match='mẫu giọng'):
        pipeline.synthesize_long('Xin chào', ref, reference_audio=str(ref))
    assert ref.read_bytes() == before and not fake_tts


def test_isolated_staging_and_failed_export_preserves_destination(tmp_path, fake_tts, monkeypatch):
    dest = tmp_path/'out.wav'; write_wav(dest)
    old = dest.read_bytes(); paths = []
    def fail(inputs, output, **kwargs):
        paths.append(Path(output)); write_wav(output)
        raise RuntimeError('export failed')
    monkeypatch.setattr(pipeline, 'concat_audio', fail)
    for _ in range(2):
        with pytest.raises(RuntimeError, match='export failed'):
            pipeline.synthesize_long('Xin chào', dest)
        assert dest.read_bytes() == old
    assert paths[0] != paths[1]
    assert all(not p.parent.exists() for p in paths)
    assert len(fake_tts) == 1


def test_export_cannot_overwrite_other_checkpoint(tmp_path, fake_tts):
    pipeline.synthesize_long('Xin chào', tmp_path/'out.wav')
    chunk = next(pipeline.PROJECT_DIR.glob('*/chunk_*.wav'))
    before = chunk.read_bytes()
    with pytest.raises(ValueError, match='checkpoint'):
        pipeline.synthesize_long('Tạm biệt', chunk)
    assert chunk.read_bytes() == before and len(fake_tts) == 1


def test_cancel_during_merge_keeps_existing_output(tmp_path, fake_tts, monkeypatch):
    import threading
    cancel = threading.Event()
    dest = tmp_path/'out.wav'; write_wav(dest)
    old = dest.read_bytes()
    def merge(inputs, output, **kwargs):
        write_wav(output)
        cancel.set()
    monkeypatch.setattr(pipeline, 'concat_audio', merge)
    with pytest.raises(pipeline.Cancelled):
        pipeline.synthesize_long('Xin chào', dest, cancel=cancel)
    assert dest.read_bytes() == old
    assert not list(tmp_path.glob('.vnvoice-export-*'))
