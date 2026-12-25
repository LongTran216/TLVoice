import shutil
import wave
import math
import struct
import pytest
from vnvoice.audio_mixer import mix_audio


def tone(path, seconds):
    with wave.open(str(path), 'wb') as w:
        w.setparams((1,2,8000,0,'NONE','not compressed'))
        w.writeframes(b''.join(struct.pack('<h', int(10000*math.sin(i*.12))) for i in range(int(seconds*8000))))

@pytest.mark.skipif(not shutil.which('ffmpeg'), reason='FFmpeg required')
@pytest.mark.parametrize('duck,normalize,music', [(True,True,True),(False,False,False),(True,False,False)])
def test_real_mix(tmp_path, duck, normalize, music):
    a,b,c,o = [tmp_path / (x+'.wav') for x in 'abco']
    tone(a,2); tone(b,1); tone(c,3)
    mix_audio(a,b,o,music=c if music else None,duck=duck,normalize=normalize)
    with wave.open(str(o)) as w:
        assert w.getnchannels()==2 and w.getframerate()==48000
        assert abs(w.getnframes()/48000-(3 if music else 2))<.08
        samples=struct.unpack('<'+'h'*(w.getnframes()*2),w.readframes(w.getnframes()))
        assert max(map(abs,samples)) < 30000

def test_reject_overwrite_and_invalid_gain(tmp_path):
    a,b=tmp_path/'a.wav',tmp_path/'b.wav'; tone(a,1);tone(b,1)
    before=a.read_bytes()
    with pytest.raises(ValueError): mix_audio(a,b,a)
    with pytest.raises(ValueError): mix_audio(a,b,tmp_path/'out.wav',original_gain=float('nan'))
    assert a.read_bytes()==before

def test_failure_keeps_output(tmp_path):
    a,b,o=[tmp_path/(x+'.wav') for x in 'abo']; tone(a,1);b.write_bytes(b'invalid');o.write_bytes(b'old')
    with pytest.raises(RuntimeError): mix_audio(a,b,o)
    assert o.read_bytes()==b'old'

@pytest.mark.skipif(not shutil.which('ffmpeg'), reason='FFmpeg required')
def test_fades(tmp_path):
    a,b,o=[tmp_path/(x+'.wav') for x in 'abo']; tone(a,2);tone(b,2)
    mix_audio(a,b,o,duck=False,normalize=False,fade_in=.5,fade_out=.5)
    with wave.open(str(o)) as w:
        values=struct.unpack('<'+'h'*(w.getnframes()*2),w.readframes(w.getnframes()))
    assert max(map(abs,values[:960])) < 500
    assert max(map(abs,values[-960:])) < 500
    assert max(map(abs,values[48000:96000])) > 1000

def test_cancel_preserves_existing(tmp_path):
    from threading import Event
    from vnvoice.task_runtime import TaskCancelled
    a,b,o=[tmp_path/(x+'.wav') for x in 'abo']; tone(a,1);tone(b,1);o.write_bytes(b'old')
    event=Event();event.set()
    with pytest.raises(TaskCancelled): mix_audio(a,b,o,cancel=event)
    assert o.read_bytes()==b'old'
    assert not list(tmp_path.glob('.mix-*'))

def test_invalid_fade(tmp_path):
    a,b,o=[tmp_path/(x+'.wav') for x in 'abo']; tone(a,1);tone(b,1)
    with pytest.raises(ValueError): mix_audio(a,b,o,fade_out=-1)

@pytest.mark.skipif(not shutil.which('ffmpeg'), reason='FFmpeg required')
def test_two_pass_loudness_and_long_voice(tmp_path):
    import subprocess, json, re
    a,b,o=[tmp_path/(x+'.wav') for x in 'abo']; tone(a,1);tone(b,4)
    events=[]
    mix_audio(a,b,o,progress=lambda *x:events.append(x))
    with wave.open(str(o)) as w:
        assert abs(w.getnframes()/48000-4)<.08
        w.setpos(3*48000)
        assert max(map(abs,struct.unpack('<'+'h'*9600,w.readframes(4800))))>1000
    p=subprocess.run(['ffmpeg','-hide_banner','-i',str(o),'-af','loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json','-f','null','-'],capture_output=True,text=True,check=True)
    d=json.loads(re.findall(r'\{[^{}]+\}',p.stderr,re.S)[-1])
    assert abs(float(d['input_i'])+16)<1
    assert [x[0] for x in events]==sorted(x[0] for x in events)
    assert events[-1][0]==100

@pytest.mark.skipif(not shutil.which('ffmpeg'), reason='FFmpeg required')
def test_silent_mix(tmp_path):
    a,b,o=[tmp_path/(x+'.wav') for x in 'abo']; tone(a,1);tone(b,1)
    mix_audio(a,b,o,original_gain=0,narration_gain=0)
    with wave.open(str(o)) as w: assert not any(w.readframes(w.getnframes()))
