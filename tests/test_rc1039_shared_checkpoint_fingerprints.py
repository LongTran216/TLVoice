"""Real file hashing, checkpoint key compatibility and memory bounds."""
import hashlib
import os
from pathlib import Path
from threading import Event
from unittest.mock import patch

import pytest

from vnvoice import asr_checkpoint as c, source_digest_memo as memo, decoded_audio_cache as pcm


@pytest.fixture
def assets(tmp_path):
    wav=tmp_path/'audio.wav'; wav.write_bytes(b'pcm'*10000)
    model=tmp_path/'model'; model.write_bytes(b'weights')
    return wav,model


def count_hash_bytes(monkeypatch):
    original=hashlib.sha256; reads=[]
    class Counter:
        def __init__(self,*a,**kw):
            self.inner=original(*a,**kw)
        def update(self,block):
            reads.append(len(block)); self.inner.update(block)
        def __getattr__(self,name): return getattr(self.inner,name)
    monkeypatch.setattr(hashlib,'sha256',Counter)
    return reads


def test_implicit_checkpoint_reuses_raw_digest(assets,monkeypatch,tmp_path):
    wav,model=assets
    monkeypatch.setattr(memo,'change_token',lambda p:Path(p).stat().st_ctime_ns)
    options=[['stage',i] for i in range(5)]
    expected=[c.checkpoint_path(tmp_path,wav,model,o,fingerprints=c.AudioFingerprintSession(tmp_path)) for o in options]
    reads=count_hash_bytes(monkeypatch)
    actual=[c.checkpoint_path(tmp_path,wav,model,o) for o in options]
    assert actual==expected and len(set(actual))==5
    assert reads==[30000]


def test_shared_session_reuses_existing_raw_namespace(assets,monkeypatch,tmp_path):
    wav,_=assets
    monkeypatch.setattr(memo,'change_token',lambda p:Path(p).stat().st_ctime_ns)
    expected,_=memo.memoized_digest(wav,pcm.source_signature,pcm.digest,pcm.check,None)
    session=c.AudioFingerprintSession(tmp_path,shared=True)
    assert session.digest(wav)==expected
    assert session.report=={'pcm_hash_hits':1}


def test_shared_session_rehashes_same_size_mtime_edit(assets,monkeypatch,tmp_path):
    wav,_=assets
    # Explicitly simulate a trusted change token, even on platforms where
    # creation time is not a write-time indicator.
    version=[1]
    monkeypatch.setattr(memo,'change_token',lambda _:version[0])
    first=c.AudioFingerprintSession(tmp_path,shared=True).digest(wav)
    st=wav.stat(); wav.write_bytes(b'new'*10000); os.utime(wav,ns=(st.st_atime_ns,st.st_mtime_ns)); version[0]+=1
    session=c.AudioFingerprintSession(tmp_path,shared=True)
    assert session.digest(wav)==hashlib.sha256(b'new'*10000).hexdigest()!=first
    assert session.report['pcm_hash_reads']==1


def test_no_trusted_token_means_full_hash(assets,monkeypatch,tmp_path):
    wav,_=assets
    monkeypatch.setattr(memo,'change_token',lambda _:None)
    session=c.AudioFingerprintSession(tmp_path,shared=True)
    assert session.digest(wav)==session.digest(wav)
    assert session.report=={'pcm_hash_reads':2,'pcm_hash_bytes':60000}


def test_external_file_does_not_use_shared_memo(assets,tmp_path):
    wav,_=assets
    session=c.AudioFingerprintSession(tmp_path/'private',shared=True)
    session.digest(wav); session.digest(wav)
    assert session.report=={'pcm_hash_reads':2,'pcm_hash_bytes':60000}


def test_task_local_cache_is_bounded_and_lru(tmp_path):
    session=c.AudioFingerprintSession(tmp_path)
    files=[]
    for i in range(64):
        path=tmp_path/str(i); path.write_bytes(str(i).encode()); session.digest(path); files.append(path)
    session.digest(files[0]); path=tmp_path/'extra'; path.write_bytes(b'extra'); session.digest(path)
    assert len(session._cache)==64 and files[0] in session._cache and files[1] not in session._cache


def test_shared_cache_hit_cancellation(assets,tmp_path,monkeypatch):
    wav,_=assets
    monkeypatch.setattr(memo,'change_token',lambda p:Path(p).stat().st_ctime_ns)
    session=c.AudioFingerprintSession(tmp_path,shared=True); session.digest(wav)
    stop=Event(); stop.set()
    with pytest.raises(InterruptedError): session.digest(wav,stop)
    assert not session.report.get('pcm_hash_hits')


def test_shared_change_during_digest_rejected(assets,tmp_path,monkeypatch):
    wav,_=assets
    monkeypatch.setattr(memo,'change_token',lambda p:Path(p).stat().st_ctime_ns)
    original=pcm.digest
    def mutate(p,cancel):
        result=original(p,cancel); p.write_bytes(b'changed'); return result
    monkeypatch.setattr(pcm,'digest',mutate)
    with pytest.raises(ValueError,match='PCM'):
        c.AudioFingerprintSession(tmp_path,shared=True).digest(wav)


def test_local_hit_rechecks_signature(assets,tmp_path):
    wav,_=assets
    session=c.AudioFingerprintSession(tmp_path); session.digest(wav)
    sig=session._signature(wav)
    with patch.object(session,'_signature',side_effect=[sig,(*sig[:-1],sig[-1]+1)]):
        with pytest.raises(ValueError,match='PCM'): session.digest(wav)
    assert not session._cache


def test_repeated_consensus_evidence_does_not_rehash(assets,monkeypatch,tmp_path):
    from vnvoice import asr_evidence_cache as e, resource_runtime as r
    from vnvoice.video_tools import Cue
    wav,model=assets
    monkeypatch.setattr(memo,'change_token',lambda p:Path(p).stat().st_ctime_ns)
    monkeypatch.setattr(r,'memory_snapshot',lambda:None)
    reads=count_hash_bytes(monkeypatch); calls=[]
    def compute():
        calls.append(1); return [dict(row=1,reference_text='x',event='speech')]
    def run():
        return e.evidence(wav,[Cue(0,1000,'x')],[0],'sensevoice','zh',model,compute,checkpoint_dir=tmp_path/'cache')
    assert run()==run()==run()
    assert calls==[1] and reads.count(30000)==1
