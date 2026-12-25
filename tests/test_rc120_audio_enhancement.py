import math
import shutil
import struct
import threading
import wave
from dataclasses import asdict
import pytest
from vnvoice.speech_preprocessing import enhance_asr_pcm
from vnvoice.autonomous import Production

@pytest.fixture
def pcm(tmp_path):
    path=tmp_path/'original.wav'
    with wave.open(str(path),'wb') as w:
        w.setparams((1,2,16000,0,'NONE',''))
        w.writeframes(b''.join(struct.pack('<h',int(3000*math.sin(i*.13)+1500*math.sin(i*.012))) for i in range(32000)))
    return path

@pytest.mark.parametrize('mode',['speech_band','noise_light'])
def test_filter_preserves_source_and_sample_count(pcm,tmp_path,mode):
    if not shutil.which('ffmpeg'): pytest.skip('ffmpeg unavailable')
    original=pcm.read_bytes(); dest=tmp_path/'processed.wav'
    enhance_asr_pcm(pcm,dest,mode)
    assert pcm.read_bytes()==original
    with wave.open(str(dest),'rb') as w:
        assert (w.getnframes(),w.getframerate(),w.getnchannels(),w.getsampwidth())==(32000,16000,1,2)
        assert any(w.readframes(32000))
    assert dest.read_bytes()!=original

def test_cancel_and_no_overwrite(pcm,tmp_path):
    stop=threading.Event();stop.set(); target=tmp_path/'existing.wav';target.write_bytes(b'old')
    with pytest.raises(InterruptedError): enhance_asr_pcm(pcm,target,'noise_light',stop)
    assert target.read_bytes()==b'old'
    with pytest.raises(ValueError): enhance_asr_pcm(pcm,pcm,'speech_band')

def test_batch_roundtrip():
    config=Production('a','b',asr_audio_enhancement='noise_light')
    assert Production(**asdict(config))==config
    assert Production('a','b').asr_audio_enhancement=='off'

@pytest.mark.parametrize('mode',['speech_band','noise_light'])
def test_impulse_timing(tmp_path,mode):
    if not shutil.which('ffmpeg'): pytest.skip('ffmpeg unavailable')
    source=tmp_path/'impulse.wav'; target=tmp_path/'result.wav'
    samples=[0]*32000; samples[8000]=20000
    with wave.open(str(source),'wb') as w:
        w.setparams((1,2,16000,0,'NONE',''));w.writeframes(struct.pack('<32000h',*samples))
    enhance_asr_pcm(source,target,mode)
    with wave.open(str(target),'rb') as w: result=struct.unpack('<32000h',w.readframes(32000))
    assert abs(max(range(len(result)),key=lambda i:abs(result[i]))-8000)<=4
