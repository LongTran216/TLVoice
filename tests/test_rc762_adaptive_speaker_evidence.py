import os
import pytest
from vnvoice import speaker_result_cache as sc, speaker_embedding_cache as ec
from vnvoice import source_digest_memo as memo, speech_pcm_identity as pcm
from test_rc81_scheduler import fixture_audio


def test_shared_hashes_preserve_exact_cache_identity(tmp_path, monkeypatch):
    wav = fixture_audio(tmp_path, monkeypatch)
    if memo.change_token(wav) is None:
        pytest.skip('Filesystem lacks reliable change token')
    monkeypatch.setattr(ec, 'version', lambda _: 'test')
    monkeypatch.delenv('VNVOICE_DISABLE_SPEAKER_CACHE', raising=False)
    calls = []
    original = sc.digest
    def counted(path, cancel):
        calls.append(path.name)
        return original(path, cancel)
    monkeypatch.setattr(sc, 'digest', counted)
    original_pcm = pcm.soundfile_digest
    def counted_pcm(path, cancel):
        calls.append(path.name)
        return original_pcm(path, cancel)
    monkeypatch.setattr(pcm, 'soundfile_digest', counted_pcm)
    monkeypatch.setattr(ec, 'digest', counted)
    first = sc.identity(wav, tmp_path, 0)
    assert first is not None
    assert sc.identity(wav, tmp_path, 0) == first
    assert ec.EmbeddingCache(tmp_path/'cache', tmp_path/'embedding.onnx', 16000, 1, lambda _: None).identity
    assert calls == ['segmentation.onnx', 'embedding.onnx', 'source.wav']
    rows = [[0, 800, 'Speaker 1', None]]
    sc.save(tmp_path/'results', first, 0, rows)
    assert sc.load(tmp_path/'results', first, 0) == rows
    assert sc.identity(wav, tmp_path, 2) != first
    assert len(calls) == 3


def test_model_change_same_size_mtime_invalidates_both(tmp_path, monkeypatch):
    wav = fixture_audio(tmp_path, monkeypatch)
    if memo.change_token(wav) is None:
        pytest.skip('Filesystem lacks reliable change token')
    monkeypatch.setattr(ec, 'version', lambda _: 'test')
    monkeypatch.delenv('VNVOICE_DISABLE_SPEAKER_CACHE', raising=False)
    model = tmp_path/'embedding.onnx'
    old = sc.identity(wav, tmp_path, 0)
    cache = ec.EmbeddingCache(tmp_path/'cache', model, 16000, 1, lambda _: None)
    stamp = model.stat()
    model.write_bytes(b'other')
    os.utime(model, ns=(stamp.st_atime_ns, stamp.st_mtime_ns))
    assert sc.identity(wav, tmp_path, 0) != old
    assert not cache.unchanged()
    with pytest.raises(RuntimeError): cache([1., 2.])


def test_no_change_token_falls_back_to_full_hash(tmp_path, monkeypatch):
    wav = fixture_audio(tmp_path, monkeypatch)
    monkeypatch.setattr(memo, 'change_token', lambda _: None)
    calls = []
    original = sc.digest
    def counted(path, cancel):
        calls.append(path.name)
        return original(path, cancel)
    monkeypatch.setattr(sc, 'digest', counted)
    original_pcm = pcm.soundfile_digest
    def counted_pcm(path, cancel):
        calls.append(path.name)
        return original_pcm(path, cancel)
    monkeypatch.setattr(pcm, 'soundfile_digest', counted_pcm)
    assert sc.identity(wav, tmp_path, 0) == sc.identity(wav, tmp_path, 0)
    assert len(calls) == 6


def test_cancelled_identity_does_not_return_cached_result(tmp_path, monkeypatch):
    import threading
    wav = fixture_audio(tmp_path, monkeypatch)
    assert sc.identity(wav, tmp_path, 0)
    cancel = threading.Event(); cancel.set()
    with pytest.raises(InterruptedError): sc.identity(wav, tmp_path, 0, cancel)
