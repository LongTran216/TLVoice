import numpy as np
import pytest
import soundfile as sf
from threading import Event
from vnvoice import subtitle_dubbing as d
from vnvoice.video_tools import Cue

@pytest.mark.parametrize('value',[float('nan'),float('inf'),-float('inf')])
def test_nonfinite_audio_only_rejected(tmp_path,value):
    with pytest.raises(ValueError,match='Timecode'):
        d.render_subtitle_dubbing([Cue(0,value,'test')],str(tmp_path/'out.wav'))

@pytest.mark.parametrize('kind',['trim','pause'])
def test_recovery_cancel(tmp_path,kind):
    e=Event(); e.set()
    src=tmp_path/'source.wav'; dst=tmp_path/'out.wav'
    sf.write(src,np.r_[np.ones(2400)*.2,np.zeros(24000),np.ones(2400)*.2],24000)
    with pytest.raises(InterruptedError):
        if kind=='trim': d.trim_digital_padding(src,dst,cancel=e)
        else: d.compress_digital_pauses(src,dst,1000,cancel=e)
    assert not dst.exists()

def test_cache_hit_decodes_only_private_snapshot(tmp_path,monkeypatch):
    src=tmp_path/'input.wav'; sf.write(src,np.full(26400,.2),24000)
    def filt(src,dst,tempo,rate,cancel=None):
        sf.write(dst,np.full(int(sf.info(src).frames/tempo),.2),rate)
    monkeypatch.setattr(d,'run_audio_filter',filt)
    opts=dict(checkpoint_dir=tmp_path/'cache')
    d.fit_cached_audio(src,tmp_path,0,1.1,24000,1.3,24000,**opts)
    real=d.validate_voice_audio; calls=[]
    def counted(path,*a,**kw):
        calls.append(path); return real(path,*a,**kw)
    monkeypatch.setattr(d,'validate_voice_audio',counted)
    result,_=d.fit_cached_audio(src,tmp_path,1,1.1,24000,1.3,24000,**opts)
    assert calls==[result]
    assert result.name.endswith('_cached_fit.wav')

def test_pause_guard_custom_keep(tmp_path):
    src=tmp_path/'input.wav'; out=tmp_path/'out.wav'
    pcm=np.r_[np.ones(1000,dtype='int16')*500,np.zeros(10000,dtype='int16'),np.ones(1000,dtype='int16')*500]
    sf.write(src,pcm,24000)
    assert d.compress_digital_pauses(src,out,1000,keep_ms=500)==len(pcm)
    assert not out.exists()

def test_changed_voice_reference_does_not_publish_checkpoint(tmp_path,monkeypatch):
    import vnvoice.db, vnvoice.service
    ref=tmp_path/'ref.wav'; sf.write(ref,np.full(2400,.2),24000)
    monkeypatch.setattr(vnvoice.db,'get_voice',lambda name:{'reference_path':str(ref)})
    def synth(text,out,voice=''):
        sf.write(out,np.full(2400,.2),24000)
        sf.write(ref,np.full(4800,.3),24000)
    monkeypatch.setattr(vnvoice.service,'synthesize',synth)
    monkeypatch.setattr(d,'run_audio_filter',lambda src,dst,tempo,rate,cancel=None:sf.write(dst,np.full(2400,.2),rate))
    target=tmp_path/'out.wav'; target.write_bytes(b'old')
    cache=tmp_path/'cache'
    with pytest.raises(RuntimeError,match='Mẫu giọng đã thay đổi'):
        d.render_subtitle_dubbing([Cue(0,500,'test')],str(target),voice='sample',checkpoint_dir=cache,target_duration_ms=1000)
    assert target.read_bytes()==b'old'
    assert not list(cache.glob('*.wav'))
