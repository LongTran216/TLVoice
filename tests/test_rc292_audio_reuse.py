import wave
import pytest
from vnvoice import audio_tools as audio


def make(path, rate=16000, sample=200):
    with wave.open(str(path),'wb') as f:
        f.setparams((1,2,rate,0,'NONE',''))
        f.writeframes(sample.to_bytes(2,'little',signed=True)*(rate//4))


def test_mixed_pcm_reuses_compatible_inputs(tmp_path, monkeypatch):
    if not audio.ffmpeg_available(): pytest.skip('FFmpeg required')
    a,b,c,out=[tmp_path/f'{n}.wav' for n in 'abco']
    make(a); make(b,24000); make(c,sample=-300)
    calls=[]; real=audio._run_ffmpeg
    def run(args, **kw):
        calls.append(args); return real(args,**kw)
    monkeypatch.setattr(audio,'_run_ffmpeg',run)
    audio.concat_audio([a,b,c],out)
    assert len(calls)==1  # RC612: direct PCM assembly after normalization
    assert calls[0][1]==b
    with wave.open(str(out),'rb') as f:
        assert f.getframerate()==16000 and f.getnframes()==12000
        assert f.readframes(4000)==b'\xc8\x00'*4000
        f.setpos(8000)
        assert f.readframes(4000)==b'\xd4\xfe'*4000


def test_source_changed_during_probe(tmp_path, monkeypatch):
    src=tmp_path/'a.wav'; out=tmp_path/'out.wav'; make(src); out.write_bytes(b'old')
    real=audio._audio_info
    def probe(path):
        info=real(path); make(src,24000); return info
    monkeypatch.setattr(audio,'_audio_info',probe)
    with pytest.raises(RuntimeError,match='thay đổi'): audio.concat_audio([src],out)
    assert out.read_bytes()==b'old'


def test_stream_truncation(tmp_path):
    src=tmp_path/'a.wav'; out=tmp_path/'out.wav'; make(src)
    src.write_bytes(src.read_bytes()[:-2])
    with pytest.raises(ValueError,match='cắt cụt'): audio._concat_wave([src],out)
