import hashlib
import threading
from unittest.mock import patch
import pytest
from vnvoice.asr_checkpoint import AudioFingerprintSession, checkpoint_path


def test_private_pcm_shared_across_stage_keys(tmp_path):
    wav=tmp_path/'audio.wav'; wav.write_bytes(b'pcm'*10000)
    model=tmp_path/'model'; model.write_bytes(b'weights')
    report={}; session=AudioFingerprintSession(tmp_path,report)
    keys=[checkpoint_path(tmp_path,wav,model,[i],fingerprints=session) for i in range(4)]
    assert keys==[checkpoint_path(tmp_path,wav,model,[i]) for i in range(4)]
    assert len(set(keys))==4
    assert report==dict(pcm_hash_reads=1,pcm_hash_bytes=30000,pcm_hash_hits=3)


def test_changed_pcm_rehashed(tmp_path):
    wav=tmp_path/'audio.wav'; wav.write_bytes(b'aaa')
    session=AudioFingerprintSession(tmp_path)
    first=session.digest(wav)
    wav.write_bytes(b'bbb')
    assert session.digest(wav)==hashlib.sha256(b'bbb').hexdigest()!=first


def test_external_pcm_not_reused(tmp_path):
    private=tmp_path/'private'; private.mkdir()
    wav=tmp_path/'audio.wav'; wav.write_bytes(b'aaa')
    session=AudioFingerprintSession(private)
    session.digest(wav); session.digest(wav)
    assert session.report['pcm_hash_reads']==2
    assert not session.report.get('pcm_hash_hits')


def test_cancel_cache_hit(tmp_path):
    wav=tmp_path/'audio.wav'; wav.write_bytes(b'aaa')
    session=AudioFingerprintSession(tmp_path); session.digest(wav)
    cancel=threading.Event(); cancel.set()
    with pytest.raises(InterruptedError): session.digest(wav,cancel)


def test_changed_during_hash_rejected(tmp_path):
    wav=tmp_path/'audio.wav'; wav.write_bytes(b'aaa')
    session=AudioFingerprintSession(tmp_path)
    with patch.object(session,'_signature',side_effect=[(1,2,3,4,5),(1,2,3,4,6)]):
        with pytest.raises(ValueError,match='PCM'): session.digest(wav)
    assert not session._cache
