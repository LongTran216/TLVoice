import struct
import threading
import wave
import pytest
from vnvoice import speech_pcm_identity as pcm, speech_map_cache as vad
from vnvoice import speaker_result_cache as speaker
from vnvoice import decoded_audio_cache as raw, source_digest_memo as memo


def make_wav(path, data=b'\x01\x00\xff\x7f\x00\x80'*16000, metadata=False):
    with wave.open(str(path), 'wb') as f:
        f.setparams((1,2,16000,0,'NONE',''))
        f.writeframes(data)
    if metadata:
        data=path.read_bytes()
        chunk=b'JUNK'+struct.pack('<I', 8)+b'metadata'
        path.write_bytes(data[:4]+struct.pack('<I', len(data)-8+len(chunk))+data[8:36]+chunk+data[36:])
    return path


@pytest.fixture
def pair(tmp_path):
    return make_wav(tmp_path/'a.wav'), make_wav(tmp_path/'b.wav', metadata=True)


def test_two_decoders_same_exact_pcm(pair):
    a,b=pair
    assert a.read_bytes()!=b.read_bytes()
    assert pcm.identity(a)==pcm.identity(b)==pcm.identity(a,decoder='soundfile')==pcm.identity(b,decoder='soundfile')


def test_vad_reuses_across_wav_metadata(pair, tmp_path, monkeypatch):
    monkeypatch.setattr(vad,'runtime_identity',lambda: ['test'])
    calls=[]
    def scan(*args):
        calls.append(1)
        return [(10,100)],48000
    for p in pair:
        assert vad.scan_cached(scan,p,{},checkpoint_dir=tmp_path/'cache')==([(10,100)],48000)
    assert calls==[1]
    vad.scan_cached(scan,pair[1],{'threshold':.3},checkpoint_dir=tmp_path/'cache')
    assert calls==[1,1]


def test_speaker_reuses_across_wav_metadata(pair,tmp_path,monkeypatch):
    monkeypatch.setattr(speaker,'version',lambda _: 'test')
    for name in ('embedding.onnx','segmentation.onnx'):
        (tmp_path/name).write_bytes(b'model')
    a,b=pair
    ident=speaker.identity(a,tmp_path,0)
    assert ident and speaker.identity(b,tmp_path,0)==ident
    rows=[[0,800,'A',None]]
    speaker.save(tmp_path/'cache',ident,0,rows)
    assert speaker.load(tmp_path/'cache',speaker.identity(b,tmp_path,0),0)==rows
    assert speaker.identity(b,tmp_path,2)!=ident
    make_wav(b,b'\x02\x00'*48000,metadata=True)
    assert speaker.identity(b,tmp_path,0)!=ident


def test_raw_and_pcm_hash_namespaces_do_not_collide(pair):
    a,_=pair
    for _ in range(2):
        exact,_=memo.memoized_digest(a,raw.source_signature,raw.digest,raw.check,None)
        canonical,frames=pcm.identity(a)
        assert exact==raw.digest(a,None) and exact!=canonical and frames==48000


def test_mutated_file_not_published(pair,monkeypatch):
    a,_=pair
    original=pcm.wave_digest
    def mutate(p,cancel):
        result=original(p,cancel)
        make_wav(p,b'\x00\x00'*48000)
        return result
    monkeypatch.setattr(pcm,'wave_digest',mutate)
    memo._entries.clear()
    with pytest.raises(RuntimeError): pcm.identity(a)


def test_invalid_and_cancelled_pcm(pair):
    a,_=pair
    event=threading.Event(); event.set()
    with pytest.raises(InterruptedError): pcm.identity(a,event)
    a.write_bytes(a.read_bytes()[:-2])
    with pytest.raises(ValueError): pcm.identity(a)


def test_actual_soundfile_decode_unchanged(pair):
    import soundfile as sf
    import numpy as np
    a,b=pair
    for path in (a,b):
        x,rate=sf.read(path,dtype='float32')
        assert rate==16000
        assert np.array_equal(x, np.tile(np.array([1,32767,-32768],dtype=np.float32)/32768,16000))


def test_cache_hit_revalidates_after_progress(pair,tmp_path,monkeypatch):
    a,_=pair
    monkeypatch.setattr(vad,'runtime_identity',lambda: ['test'])
    calls=[]
    def scan(*args):
        calls.append(1)
        return ([(10,100)] if len(calls)==1 else [(200,300)]),48000
    root=tmp_path/'cache'
    vad.scan_cached(scan,a,{},checkpoint_dir=root)
    def changed(*args): make_wav(a,b'\x03\x00'*48000)
    assert vad.scan_cached(scan,a,{},progress=changed,checkpoint_dir=root)==([(200,300)],48000)
    assert calls==[1,1]


def test_invalidated_cache_fallback_does_not_repeat_failing_scan(pair,tmp_path,monkeypatch):
    a,_=pair
    monkeypatch.setattr(vad,'runtime_identity',lambda: ['test'])
    old=pcm.identity
    stamps=[]
    def changing(*args,**kwargs):
        stamps.append(1)
        return old(*args,**kwargs) if len(stamps)==1 else ('changed',48000)
    monkeypatch.setattr(pcm,'identity',changing)
    calls=[]
    def scan(*args):
        calls.append(1)
        raise RuntimeError('model failed')
    with pytest.raises(RuntimeError,match='model failed'):
        vad.scan_cached(scan,a,{},checkpoint_dir=tmp_path/'cache')
    assert calls==[1]
