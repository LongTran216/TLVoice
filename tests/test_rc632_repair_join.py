import wave
import threading
import pytest
from vnvoice.adaptive_speech_repair import prepare_repair_join, synthesize_repair

def write(p, samples, rate=24000, channels=1):
    with wave.open(str(p),'wb') as f:
        f.setparams((channels,2,rate,0,'NONE','')); f.writeframes(samples)
    return p

def read(p):
    with wave.open(str(p),'rb') as f: return f.readframes(f.getnframes())

@pytest.mark.parametrize('channels',[1,2])
def test_join_preserves_nonzero_and_outer_edges(tmp_path,channels):
    z=b'\0\0'*channels; v=b'\x01\0'*channels
    a=write(tmp_path/'a.wav',z*100+v*6000+z*12000,channels=channels)
    b=write(tmp_path/'b.wav',z*12000+v*6000+z*200,channels=channels)
    result=prepare_repair_join([a,b],tmp_path)
    assert b''.join(map(read,result))==z*100+v*6000+z*8400+v*6000+z*200
    assert read(a).endswith(z*12000) and read(b).startswith(z*12000)

def test_short_pause_and_quiet_speech_unchanged(tmp_path):
    a=write(tmp_path/'a.wav',b'\x01\0'*24000+b'\0\0'*3000)
    b=write(tmp_path/'b.wav',b'\0\0'*3000+b'\x01\0'*24000)
    assert prepare_repair_join([a,b],tmp_path)==[a,b]

def test_mixed_rates_unchanged(tmp_path):
    a=write(tmp_path/'a.wav',b'\x01\0'*6000+b'\0\0'*24000)
    b=write(tmp_path/'b.wav',b'\0\0'*24000+b'\x01\0'*6000,rate=16000)
    assert prepare_repair_join([a,b],tmp_path)==[a,b]

def test_cancel(tmp_path):
    a=write(tmp_path/'a.wav',b'\x01\0'*6000+b'\0\0'*24000)
    b=write(tmp_path/'b.wav',b'\0\0'*24000+b'\x01\0'*6000)
    cancel=threading.Event(); cancel.set()
    with pytest.raises(InterruptedError): prepare_repair_join([a,b],tmp_path,cancel=cancel)

def test_real_pcm_repair(tmp_path):
    z=b'\0\0'; v=b'\0\x10'
    def synth(t,p): write(p,v*6000+z*12000 if t=='a' else z*12000+v*6000)
    out=tmp_path/'result.wav'
    synthesize_repair(('a','b'),out,synth)
    assert read(out)==v*6000+z*8400+v*6000
    assert not list(tmp_path.glob('tts-clause-repair-*'))
