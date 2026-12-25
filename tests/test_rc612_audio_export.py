import wave
import pytest
from vnvoice import audio_tools as audio


def make(path, rate=16000, value=200):
    with wave.open(str(path), 'wb') as f:
        f.setparams((1,2,rate,0,'NONE',''))
        f.writeframes(value.to_bytes(2,'little',signed=True)*(rate//4))


def test_duplicate_probes_preserve_occurrences(tmp_path, monkeypatch):
    a=tmp_path/'a.wav'; out=tmp_path/'out.wav'; make(a)
    real=audio._audio_info; calls=[]
    def probe(p):
        calls.append(p); return real(p)
    monkeypatch.setattr(audio,'_audio_info',probe)
    audio.concat_audio([a]*5,out)
    assert calls.count(a)==1
    with wave.open(str(out),'rb') as f:
        assert f.getnframes()==20000
        assert f.readframes(20000)==b'\xc8\x00'*20000


@pytest.mark.parametrize('suffix,expected_calls', [('wav',1),('mp3',2)])
def test_duplicate_mixed_normalization(tmp_path,monkeypatch,suffix,expected_calls):
    if not audio.ffmpeg_available(): pytest.skip('FFmpeg required')
    a=tmp_path/'a.wav'; b=tmp_path/'b.wav'; out=tmp_path/('out.'+suffix)
    make(a); make(b,24000,-300)
    real=audio._run_ffmpeg; calls=[]
    def run(args,**kw):
        calls.append(args); return real(args,**kw)
    monkeypatch.setattr(audio,'_run_ffmpeg',run)
    audio.concat_audio([a,b,b,b,a],out)
    assert len(calls)==expected_calls
    assert audio.audio_duration(out)==pytest.approx(1.25,abs=.08)
    if suffix=='wav':
        with wave.open(str(out),'rb') as f:
            assert f.getnframes()==20000
            f.setpos(4000); first=f.readframes(4000)
            assert f.readframes(4000)==first and f.readframes(4000)==first
            assert f.readframes(4000)==b'\xc8\x00'*4000


def test_changed_source_after_conversion_keeps_destination(tmp_path,monkeypatch):
    if not audio.ffmpeg_available(): pytest.skip('FFmpeg required')
    a=tmp_path/'a.wav'; b=tmp_path/'b.wav'; out=tmp_path/'out.wav'
    make(a);make(b,24000);out.write_bytes(b'old')
    real=audio._run_ffmpeg
    def run(args,**kw):
        real(args,**kw);make(b,32000)
    monkeypatch.setattr(audio,'_run_ffmpeg',run)
    with pytest.raises(RuntimeError,match='thay đổi'):
        audio.concat_audio([a,b,b],out)
    assert out.read_bytes()==b'old'
    assert not list(tmp_path.glob('vnvoice-concat-*'))
