import shutil
import subprocess
import threading
import wave
import numpy as np
import pytest
from vnvoice import acoustic_runtime as ar, asr_runtime, voice_classifier


def test_shared_pcm_real(tmp_path, monkeypatch):
    exe = shutil.which('ffmpeg')
    if not exe: pytest.skip('FFmpeg unavailable')
    source = tmp_path/'source.wav'
    subprocess.run([exe,'-v','error','-f','lavfi','-i','sine=frequency=240:sample_rate=44100:duration=3','-ac','2',str(source)],check=True)
    calls=[]
    old=asr_runtime.extract_audio
    def decode(*args,**kwargs):
        calls.append(1); return old(*args,**kwargs)
    monkeypatch.setattr(asr_runtime,'extract_audio',decode)
    cache=tmp_path/'cache'
    ar.prepare_audio(source,tmp_path/'asr.wav',checkpoint_dir=cache)
    assert ar.prepare_speaker_wav(source,tmp_path/'speaker.wav',cache,ffmpeg=exe)
    samples=[]
    def classifier(x):
        samples.append(x.copy()); return np.array([.97,.03])
    args=dict(classifier=classifier,gate=lambda x:[(0,len(x))])
    legacy=voice_classifier.analyze_cues(source,[(0,1000),(1000,2000)],exe,**args)
    original=list(samples); samples.clear()
    shared=voice_classifier.analyze_cues(source,[(0,1000),(1000,2000)],exe,pcm_checkpoint_dir=cache,**args)
    assert legacy==shared and legacy.timing==shared.timing
    assert len(original)==len(samples)==2
    for a,b in zip(original,samples): np.testing.assert_array_equal(a,b)
    assert calls==[1]


def test_recovered_not_shared(tmp_path, monkeypatch):
    target=tmp_path/'audio.wav'
    def recover(*a,**k):
        target.write_bytes(b'recovered'); return {'recovered':True}
    monkeypatch.setattr(ar,'prepare_audio',recover)
    assert not ar.prepare_speaker_wav('source',target,tmp_path)
    assert not target.exists()


def test_cancel_not_swallowed(tmp_path):
    event=threading.Event(); event.set()
    with pytest.raises(InterruptedError): ar.prepare_speaker_wav('source',tmp_path/'wav',tmp_path,cancel=event)


def test_different_executable_bypasses(tmp_path, monkeypatch):
    from vnvoice import runtime_diagnostics
    a=tmp_path/'a'; b=tmp_path/'b'; a.write_bytes(b'a'); b.write_bytes(b'b')
    monkeypatch.setattr(runtime_diagnostics,'require_executable',lambda _:str(a))
    monkeypatch.setattr(ar,'prepare_audio',lambda *a,**k:pytest.fail('wrong decoder'))
    assert not ar.prepare_speaker_wav('source',tmp_path/'wav',tmp_path,ffmpeg=str(b))


def test_wav_to_pcm_exact(tmp_path):
    p=tmp_path/'in.wav'; out=tmp_path/'out.pcm'; raw=np.arange(600000,dtype='<i2').tobytes()
    with wave.open(str(p),'wb') as w: w.setparams((1,2,16000,0,'NONE','')); w.writeframes(raw)
    ar.wav_to_pcm(p,out)
    assert out.read_bytes()==raw
