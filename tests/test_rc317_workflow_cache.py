import os
import threading
import wave
import pytest
from vnvoice import decoded_audio_cache as pcm, asr_runtime, runtime_diagnostics

@pytest.fixture
def fixture(tmp_path,monkeypatch):
    source=tmp_path/'source.mp4'; source.write_bytes(b'old')
    exe=tmp_path/'ffmpeg'; exe.write_bytes(b'exe')
    monkeypatch.setattr(runtime_diagnostics,'require_executable',lambda _:str(exe))
    return source,tmp_path/'output.wav',tmp_path/'cache'

def write_pcm(path):
    with wave.open(str(path),'wb') as f:
        f.setparams((1,2,16000,0,'NONE',''));f.writeframes(bytes(32000))
    return {'recovered':False,'duration_seconds':1}

def test_source_mutation_during_decode_preserves_output(fixture,monkeypatch):
    source,target,cache=fixture;target.write_bytes(b'previous')
    def decode(s,t,cancel=None):
        result=write_pcm(t);source.write_bytes(b'new');return result
    monkeypatch.setattr(asr_runtime,'extract_audio',decode)
    with pytest.raises(RuntimeError):pcm.prepare_audio(source,target,checkpoint_dir=cache)
    assert target.read_bytes()==b'previous'

def test_cancel_before_publish(fixture,monkeypatch):
    source,target,cache=fixture;target.write_bytes(b'previous');cancel=threading.Event()
    def decode(s,t,cancel=None):
        result=write_pcm(t);cancel.set();return result
    monkeypatch.setattr(asr_runtime,'extract_audio',decode)
    with pytest.raises(InterruptedError):pcm.prepare_audio(source,target,checkpoint_dir=cache,cancel=cancel)
    assert target.read_bytes()==b'previous'

def test_linked_cache_bypassed(fixture,monkeypatch,tmp_path):
    source,target,cache=fixture;outside=tmp_path/'outside';outside.mkdir();cache.mkdir()
    try:(cache/'decoded_pcm').symlink_to(outside,target_is_directory=True)
    except OSError:pytest.skip('symlink unavailable')
    monkeypatch.setattr(asr_runtime,'extract_audio',lambda s,t,cancel=None:write_pcm(t))
    pcm.prepare_audio(source,target,checkpoint_dir=cache)
    assert not list(outside.iterdir()) and target.exists()

def test_source_signature_same_size_mtime(fixture):
    source,_,_=fixture;before=pcm.source_signature(source);st=source.stat()
    source.write_bytes(b'new');os.utime(source,ns=(st.st_atime_ns,st.st_mtime_ns))
    if source.stat().st_ctime_ns==before[-1]:pytest.skip('metadata not distinguishable')
    assert not pcm.source_unchanged(source,before)

@pytest.mark.parametrize('kind',['stage','evidence','speaker'])
def test_recursive_cache_is_miss(tmp_path,kind):
    from vnvoice import asr_checkpoint,asr_evidence_cache,speaker_result_cache
    folder=tmp_path/('a'*64);folder.mkdir()
    path=folder/('primary.json' if kind=='stage' else 'evidence.json')
    path.write_text('['*2000+'0'+']'*2000)
    if kind=='stage': assert asr_checkpoint.load_stage(folder,'primary',1) is None
    elif kind=='evidence': assert asr_evidence_cache._load(folder,[0],None) is None
    else: assert speaker_result_cache.load(tmp_path,('a'*64,1000),0) is None
