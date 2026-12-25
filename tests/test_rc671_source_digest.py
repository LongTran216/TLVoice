import os
import threading
import wave
import pytest
from vnvoice import decoded_audio_cache as pcm, source_digest_memo as memo, asr_runtime, runtime_diagnostics


def test_shared_pcm_skips_second_full_hash(tmp_path, monkeypatch):
    source=tmp_path/'source'; source.write_bytes(b'abc'*10000)
    exe=tmp_path/'ffmpeg'; exe.write_bytes(b'exe')
    monkeypatch.setattr(runtime_diagnostics,'require_executable',lambda _:str(exe))
    calls=[]; hashes=[]
    def decode(s,t,cancel=None):
        calls.append(1)
        with wave.open(str(t),'wb') as w:
            w.setparams((1,2,16000,0,'NONE','')); w.writeframes(bytes(32000))
        return dict(recovered=False,duration_seconds=1)
    original=pcm.digest
    def digest(p,c):
        hashes.append(p.stat().st_size); return original(p,c)
    monkeypatch.setattr(pcm,'digest',digest)
    monkeypatch.setattr(asr_runtime,'extract_audio',decode)
    # Deterministic change token for portable integration test.
    monkeypatch.setattr(memo,'change_token',lambda p:p.stat().st_ctime_ns if hasattr(p,'stat') else os.stat(p).st_ctime_ns)
    a=pcm.prepare_audio(source,tmp_path/'a.wav',checkpoint_dir=tmp_path/'cache')
    b=pcm.prepare_audio(source,tmp_path/'b.wav',checkpoint_dir=tmp_path/'cache')
    assert not a['source_hash_hit'] and b['source_hash_hit'] and b['cache_hit']
    assert calls==[1] and hashes==[30000]
    assert (tmp_path/'a.wav').read_bytes()==(tmp_path/'b.wav').read_bytes()


def test_same_size_restored_mtime(tmp_path):
    p=tmp_path/'file'; p.write_bytes(b'old'); st=p.stat()
    a,_=memo.memoized_digest(p,pcm.source_signature,pcm.digest,pcm.check,None)
    before=memo.change_token(p)
    p.write_bytes(b'new'); os.utime(p,ns=(st.st_atime_ns,st.st_mtime_ns))
    if before is not None and memo.change_token(p)==before: pytest.skip('filesystem lacks distinguishable change time')
    b,hit=memo.memoized_digest(p,pcm.source_signature,pcm.digest,pcm.check,None)
    assert a!=b and not hit


def test_no_change_token_falls_back(tmp_path,monkeypatch):
    p=tmp_path/'file'; p.write_bytes(b'abc')
    monkeypatch.setattr(memo,'change_token',lambda _:None)
    for _ in range(2):
        assert not memo.memoized_digest(p,pcm.source_signature,pcm.digest,pcm.check,None)[1]


def test_cancel_and_mutation(tmp_path):
    p=tmp_path/'file'; p.write_bytes(b'abc')
    stop=threading.Event(); stop.set()
    with pytest.raises(InterruptedError): memo.memoized_digest(p,pcm.source_signature,pcm.digest,pcm.check,stop)
    def mutate(path,cancel):
        p.write_bytes(b'changed'); return 'bad'
    with pytest.raises(RuntimeError): memo.memoized_digest(p,pcm.source_signature,mutate,pcm.check,None)


def test_digest_memo_bounded(tmp_path, monkeypatch):
    monkeypatch.setattr(memo, '_entries', memo.OrderedDict())
    monkeypatch.setattr(memo, 'LIMIT', 2)
    monkeypatch.setattr(memo,'change_token',lambda _:123)
    paths=[]
    for i in range(3):
        p=tmp_path/str(i); p.write_bytes(bytes([i])); paths.append(p)
        assert not memo.memoized_digest(p,pcm.source_signature,pcm.digest,pcm.check,None)[1]
    assert len(memo._entries)==2
    assert memo.memoized_digest(paths[-1],pcm.source_signature,pcm.digest,pcm.check,None)[1]
    assert not memo.memoized_digest(paths[0],pcm.source_signature,pcm.digest,pcm.check,None)[1]
