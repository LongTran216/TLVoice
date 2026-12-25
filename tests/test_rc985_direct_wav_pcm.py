import hashlib
import struct
import threading
import wave
import numpy as np
import pytest
from vnvoice import acoustic_runtime as ar, voice_classifier as vc


def make_wav(path, raw):
    with wave.open(str(path), 'wb') as w:
        w.setparams((1,2,16000,0,'NONE','')); w.writeframes(raw)
    data = path.read_bytes()
    chunk = b'JUNK' + struct.pack('<I', 5) + b'abcde\0'
    body = data[8:36] + chunk + data[36:] + b'JUNK\x02\x00\x00\x00xx'
    path.write_bytes(b'RIFF'+struct.pack('<I',len(body))+body)


def test_layout_and_digest_nonstandard_header(tmp_path):
    raw=np.arange(600000,dtype='<i2').tobytes(); p=tmp_path/'a.wav'
    make_wav(p,raw)
    offset,n=ar.wav_pcm_layout(p)
    assert offset==58 and n==600000
    assert ar.pcm_range_digest(p,offset,n)==hashlib.sha256(raw).hexdigest()
    a=np.memmap(p,dtype='<i2',mode='r',offset=offset,shape=(n,))
    assert a.tobytes()==raw
    del a


def test_truncated_and_cancel(tmp_path):
    p=tmp_path/'a.wav'; make_wav(p,bytes(32000))
    p.write_bytes(p.read_bytes()[:-20])
    with pytest.raises(ValueError): ar.wav_pcm_layout(p)
    with pytest.raises(ValueError): ar.pcm_range_digest(p,58,16000)
    event=threading.Event(); event.set()
    with pytest.raises(InterruptedError): ar.wav_pcm_layout(p,event)
    with pytest.raises(InterruptedError): ar.pcm_range_digest(p,58,16000,event)


def test_classifier_direct_mapping_no_copy(tmp_path,monkeypatch):
    source=tmp_path/'source'; source.write_bytes(b'source')
    raw=(np.sin(np.arange(48000)*.1)*12000).astype('<i2').tobytes()
    def prepare(source,target,*args,**kwargs):
        make_wav(target,raw); return True
    monkeypatch.setattr(ar,'prepare_speaker_wav',prepare)
    monkeypatch.setattr(ar,'wav_to_pcm',lambda *a,**k:pytest.fail('extra copy'))
    seen=[]
    def classifier(x):
        seen.append(x.copy()); return np.array([.97,.03])
    results=vc.analyze_cues(source,[(0,2000)],classifier=classifier,gate=lambda x:[(0,len(x))],collect_pcm_identity=True)
    assert results.region_digests==[hashlib.sha256(raw[:64000]).hexdigest()]
    assert results.performance['counters']['pcm_copy_bytes_avoided']==len(raw)
    assert seen


def test_cache_key_same_as_raw(tmp_path,monkeypatch):
    import importlib.metadata
    monkeypatch.setattr(importlib.metadata,'version',lambda name:'test')
    raw=np.arange(1000,dtype='<i2').tobytes(); p=tmp_path/'a.wav'; q=tmp_path/'a.pcm'
    make_wav(p,raw); q.write_bytes(raw)
    assert vc._region_identity(p,None,pcm_range=ar.wav_pcm_layout(p))==vc._region_identity(q,None)
