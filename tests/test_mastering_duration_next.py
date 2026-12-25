import math
import struct
import wave
from pathlib import Path
import pytest
from vnvoice.audio_mixer import mix_audio
from vnvoice.video_mixer import mix_video_audio


def tone(path, seconds, level=10000):
    with wave.open(str(path), 'wb') as w:
        w.setparams((1, 2, 8000, 0, 'NONE', 'not compressed'))
        w.writeframes(b''.join(struct.pack('<h', int(level*math.sin(i*.12))) for i in range(int(seconds*8000))))

@pytest.mark.parametrize('duck', [True, False])
def test_trim_before_fade(tmp_path, duck):
    a,b,c,o=[tmp_path/(x+'.wav') for x in 'abco']
    tone(a, 1); tone(b, 2); tone(c, 6)
    mix_audio(a,b,o,music=c,limit_duration=2,duck=duck,normalize=False,fade_out=.5)
    with wave.open(str(o),'rb') as w:
        assert abs(w.getnframes()/w.getframerate()-2)<.02
        w.setpos(w.getnframes()-480)
        assert max(map(abs,struct.unpack('<960h',w.readframes(480))))<600

@pytest.mark.parametrize('duration',[0,-1,float('nan'),float('inf')])
def test_bad_duration_preserves_output(tmp_path,duration):
    a,b,o=[tmp_path/(x+'.wav') for x in 'abo'];tone(a,1);tone(b,1);o.write_bytes(b'old')
    with pytest.raises(ValueError):mix_audio(a,b,o,limit_duration=duration)
    assert o.read_bytes()==b'old'

def test_video_limit_passed_before_mastering(tmp_path,monkeypatch):
    import vnvoice.video_mixer as vm
    from types import SimpleNamespace
    v,b,o=[tmp_path/x for x in ('v.mp4','b.wav','o.wav')]
    v.touch();b.touch()
    monkeypatch.setattr(vm,'probe_media_duration_ms',lambda _:1250)
    monkeypatch.setattr(vm.subprocess,'run',lambda *a,**k:SimpleNamespace(stdout='1'))
    captured={}
    monkeypatch.setattr(vm,'mix_audio',lambda *a,**k:captured.update(k))
    mix_video_audio(v,o,narration=b,normalize=False,fade_out=.4)
    assert captured['limit_duration']==1.25
    assert captured['normalize'] is False and captured['fade_out']==.4
