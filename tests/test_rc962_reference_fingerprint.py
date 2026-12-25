import os
import pytest
from vnvoice import service, narration_content_cache as cache
from test_rc599_shared_audio import enabled
from test_rc162_document_production import fake_tts


def test_shared_reference_passes(tmp_path, enabled, monkeypatch):
    ref = tmp_path/'ref.wav'; ref.write_bytes(b'voice reference')
    calls = []
    original = cache.reference_fingerprint
    def counted(*a, **kw):
        calls.append(1)
        return original(*a, **kw)
    monkeypatch.setattr(cache, 'reference_fingerprint', counted)
    a, b = tmp_path/'a.wav', tmp_path/'b.wav'
    service.synthesize('Xin chào.', str(a), reference_audio=str(ref))
    assert len(calls) == 3
    calls.clear()
    service.synthesize('Xin chào.', str(b), reference_audio=str(ref))
    assert len(calls) == 2 and len(enabled) == 1
    assert a.read_bytes() == b.read_bytes()


def test_mutation_during_cache_hit_preserves_output(tmp_path, enabled, monkeypatch):
    ref = tmp_path/'ref.wav'; ref.write_bytes(b'voice reference')
    service.synthesize('Xin chào.', str(tmp_path/'a.wav'), reference_audio=str(ref))
    target = tmp_path/'b.wav'; target.write_bytes(b'previous')
    original = cache.ContentAudioCache.fetch
    def changed(self, *a, **kw):
        result = original(self, *a, **kw)
        old = ref.stat()
        ref.write_bytes(b'other reference')
        os.utime(ref, ns=(old.st_atime_ns, old.st_mtime_ns))
        return result
    monkeypatch.setattr(cache.ContentAudioCache, 'fetch', changed)
    with pytest.raises(RuntimeError, match='Mẫu giọng'):
        service.synthesize('Xin chào.', str(target), reference_audio=str(ref))
    assert target.read_bytes() == b'previous'


def test_fingerprint_detects_same_size_restored_mtime(tmp_path, monkeypatch):
    ref = tmp_path/'ref.wav'; ref.write_bytes(b'aaaa')
    old = ref.stat()
    original = cache.digest_file
    def changed(*a, **kw):
        result = original(*a, **kw)
        ref.write_bytes(b'bbbb')
        os.utime(ref, ns=(old.st_atime_ns, old.st_mtime_ns))
        return result
    monkeypatch.setattr(cache, 'digest_file', changed)
    with pytest.raises(RuntimeError, match='Mẫu giọng'):
        cache.reference_fingerprint(ref)
