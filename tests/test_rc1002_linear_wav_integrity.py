import numpy as np
import pytest
import soundfile as sf
from vnvoice import subtitle_dubbing as d

@pytest.mark.parametrize('subtype', ['PCM_U8','PCM_16','PCM_24','PCM_32','FLOAT','DOUBLE'])
@pytest.mark.parametrize('fmt', ['WAV','WAVEX'])
def test_linear_wav_extent(tmp_path, subtype, fmt):
    p=tmp_path/'voice.wav'
    sf.write(p,np.full(4800,.2),24000,format=fmt,subtype=subtype)
    assert d.validate_voice_audio(p)==4800
    p.write_bytes(p.read_bytes()[:-1000])
    with pytest.raises(d.InvalidCueAudio,match='thiếu dữ liệu PCM'):
        d.validate_voice_audio(p)

@pytest.mark.parametrize('subtype',['PCM_24','FLOAT','DOUBLE'])
def test_reject_before_normalization(tmp_path, monkeypatch, subtype):
    p=tmp_path/'voice.wav'; out=tmp_path/'out.wav'
    sf.write(p,np.full((4800,2),.2),24000,subtype=subtype)
    p.write_bytes(p.read_bytes()[:-1000]); out.write_bytes(b'old')
    monkeypatch.setattr(d,'run_audio_filter',lambda *a:pytest.fail('filter must not run'))
    with pytest.raises(d.InvalidCueAudio):
        d.normalize_owned_voice(p,out,1.2,24000)
    assert out.read_bytes()==b'old'

@pytest.mark.parametrize('subtype',['PCM_24','FLOAT'])
def test_render_recovers_only_bad_cue(tmp_path,monkeypatch,subtype):
    from vnvoice import service
    from vnvoice.video_tools import Cue
    calls=[]
    def synth(text,output,**kwargs):
        from pathlib import Path
        calls.append(text)
        sf.write(output,np.full(4800,.2),24000,subtype=subtype)
        if text=='bad' and calls.count(text)==1:
            p=Path(output); p.write_bytes(p.read_bytes()[:-1000])
    monkeypatch.setattr(service,'synthesize',synth)
    report={}
    d.render_subtitle_dubbing([Cue(0,500,'good'),Cue(500,1000,'bad')],str(tmp_path/'out.wav'),timing_out=report)
    assert calls==['good','bad','bad']
    assert report['cue_audio_recovered']==1

@pytest.mark.parametrize('endian',['LITTLE','BIG'])
def test_metadata_chunk_and_endian(tmp_path,endian):
    import struct
    p=tmp_path/'voice.wav'
    sf.write(p,np.full(4800,.2),24000,subtype='PCM_24',endian=endian)
    raw=p.read_bytes(); order='<' if endian=='LITTLE' else '>'
    chunk=b'JUNK'+struct.pack(order+'I',3)+b'abc\0'
    p.write_bytes(raw[:4]+struct.pack(order+'I',len(raw)-8+len(chunk))+raw[8:12]+chunk+raw[12:])
    assert d.validate_voice_audio(p)==4800
