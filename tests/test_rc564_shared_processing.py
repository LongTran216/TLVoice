import wave
from types import SimpleNamespace
from contextlib import nullcontext
from threading import Event
import numpy as np
import pytest
from vnvoice import speech_first, speaker_acoustic_workspace as workspace
from vnvoice.media_integrity import source_signature


def make_wav(path):
    samples=np.random.default_rng(564).integers(-12000,12000,32000,dtype=np.int16).astype('<i2')
    with wave.open(str(path),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes(samples.tobytes())
    return samples


def test_prepared_chunk_exact_and_no_second_read(tmp_path,monkeypatch):
    wav=tmp_path/'source.wav'; samples=make_wav(wav)
    a,b=1600,24000; audio=samples[a:b].astype(np.float32)/32768
    before=audio.copy(); received=[]
    class Model:
        def transcribe(self,x,**kw):
            received.append((x.copy(),kw)); x[:]=0
            return iter([SimpleNamespace(start=.1,end=.5,text='hello',words=[])]),SimpleNamespace(language='en')
    opts={'beam_size':5,'patience':1.0}
    reference,_=speech_first.transcribe(Model(),wav,[(a,b)],'en',opts,{})
    report={}
    # Keep acoustic processing identical for both paths.
    reference,_=speech_first.transcribe(Model(),wav,[(a,b)],'en',opts,{},acoustic_report={})
    real=wave.Wave_read.readframes
    def blocked(*args): pytest.fail('duplicate PCM read')
    monkeypatch.setattr(wave.Wave_read,'readframes',blocked)
    optimized,_=speech_first.transcribe(Model(),wav,[(a,b)],'en',opts,{},acoustic_report=report,prepared_chunk=audio)
    assert np.array_equal(received[-1][0],received[-2][0]); assert received[-1][1]==received[-2][1]
    assert [(r.start,r.end,r.text) for r in optimized]==[(r.start,r.end,r.text) for r in reference]
    assert np.array_equal(audio,before); assert report['prepared_chunk_hits']==1

@pytest.mark.parametrize('bad',[np.zeros(16000,dtype=np.float64),np.zeros(15999,dtype=np.float32)])
def test_bad_prepared_shape(tmp_path,bad):
    wav=tmp_path/'source.wav'; make_wav(wav)
    with pytest.raises(ValueError): speech_first.transcribe(None,wav,[(0,16000)],'en',{}, {},prepared_chunk=bad)


def test_speaker_uses_shared_pcm_and_rejects_recovered(tmp_path,monkeypatch):
    from vnvoice import decoded_audio_cache, resource_runtime, sherpa_models
    source=tmp_path/'source.wav'; make_wav(source)
    (tmp_path/'embedding.onnx').write_bytes(b'model')
    monkeypatch.setattr(resource_runtime,'model_scope',lambda **kw:nullcontext())
    monkeypatch.setattr(sherpa_models,'model_root',lambda:tmp_path)
    calls=[]; token=Event(); root=tmp_path/'checkpoints'
    def prepare(src,dst,**kw):
        calls.append((src,kw)); return {'recovered':True}
    monkeypatch.setattr(decoded_audio_cache,'prepare_audio',prepare)
    with pytest.raises(ValueError,match='AAC'):
        workspace.review_project_audio(source,source_signature(source),{}, {'suggestions':[1]},[],pcm_checkpoint_dir=root,cancel=token)
    assert calls==[(source,{'checkpoint_dir':root,'cancel':token})]


def test_shared_cache_actual_decode_once(tmp_path,monkeypatch):
    import shutil
    from vnvoice import asr_runtime, decoded_audio_cache
    if not shutil.which('ffmpeg'): pytest.skip('FFmpeg unavailable')
    source=tmp_path/'source.wav'; make_wav(source)
    original=asr_runtime.extract_audio; calls=[]
    def wrapped(*a,**kw): calls.append(1); return original(*a,**kw)
    monkeypatch.setattr(asr_runtime,'extract_audio',wrapped)
    a,b=tmp_path/'asr.wav',tmp_path/'speaker.wav'; root=tmp_path/'cache'
    decoded_audio_cache.prepare_audio(source,a,checkpoint_dir=root)
    result=decoded_audio_cache.prepare_audio(source,b,checkpoint_dir=root)
    assert result['cache_hit'] and calls==[1] and a.read_bytes()==b.read_bytes()
