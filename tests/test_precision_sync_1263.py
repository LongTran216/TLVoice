import math
import struct
import wave
from vnvoice.subtitle_ai import refine_cues_with_audio
from vnvoice.video_tools import Cue

def _wav(path, onset=0.5, duration=1.5, noise=0):
    with wave.open(str(path), 'wb') as f:
        f.setnchannels(1);f.setsampwidth(2);f.setframerate(16000)
        f.writeframes(b''.join(struct.pack('<h',int((4000 if i/16000>=onset else noise)*math.sin(2*math.pi*220*i/16000))) for i in range(int(duration*16000))))

def test_refine_late_speech(tmp_path):
    p=tmp_path/'speech.wav';_wav(p)
    cue=Cue(250,1100,'xin chào')
    out=refine_cues_with_audio([cue],p,'balanced')
    assert 440 <= out[0].start_ms <= 540
    assert out[0].end_ms == 1100 and out[0].text == 'xin chào'

def test_fast_unchanged(tmp_path):
    assert refine_cues_with_audio([Cue(100,900,'a')],tmp_path/'missing.wav','fast')[0].start_ms==100

def test_no_audio_evidence_preserves(tmp_path):
    p=tmp_path/'silent.wav';_wav(p,onset=2)
    assert refine_cues_with_audio([Cue(200,900,'a')],p)[0].start_ms==200

def test_invalid_mode(tmp_path):
    p=tmp_path/'silent.wav';_wav(p)
    import pytest
    with pytest.raises(ValueError): refine_cues_with_audio([],p,'invalid')
