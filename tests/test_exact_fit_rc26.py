import numpy as np
import soundfile as sf
from vnvoice import subtitle_dubbing as d
from vnvoice.video_tools import Cue

def test_actual_review_detects_overrun(tmp_path,monkeypatch):
    import vnvoice.service
    monkeypatch.setattr(vnvoice.service,'synthesize',lambda text,out,voice='':sf.write(out,np.full(30000,.2),24000))
    monkeypatch.setattr(d,'run_audio_filter',lambda src,dst,tempo,rate,cancel=None:sf.write(dst,np.full(30000,.2),rate))
    report=d.render_subtitle_dubbing([Cue(0,1000,'a')],str(tmp_path/'out.wav'),target_duration_ms=1000,alignment_mode='safe',review_only=True,verify_fit=True)
    assert not report['estimated_fit'] and report['rows'][0]['status']=='review'
    assert report['rows'][0]['overflow_ms']==250
    assert not (tmp_path/'out.wav').exists()

def test_actual_review_refit(tmp_path,monkeypatch):
    import vnvoice.service
    monkeypatch.setattr(vnvoice.service,'synthesize',lambda text,out,voice='':sf.write(out,np.full(26400,.2),24000))
    def filt(src,dst,tempo,rate,cancel=None):
        sf.write(dst,np.full(int(sf.info(src).frames/tempo),.2),rate)
    monkeypatch.setattr(d,'run_audio_filter',filt)
    report=d.render_subtitle_dubbing([Cue(0,1000,'a')],str(tmp_path/'out.wav'),target_duration_ms=1000,alignment_mode='safe',review_only=True,verify_fit=True)
    assert report['rows'][0]['status']=='fit' and report['rows'][0]['overflow_ms']==0

def test_real_ffmpeg_review_and_render_agree(tmp_path,monkeypatch):
    import pytest, shutil
    import vnvoice.service
    if not shutil.which('ffmpeg'): pytest.skip('ffmpeg unavailable')
    x=(.25*np.sin(np.arange(26400)*2*np.pi*220/24000)).astype('float32')
    monkeypatch.setattr(vnvoice.service,'synthesize',lambda text,out,voice='':sf.write(out,x,24000))
    args=([Cue(0,1000,'a')],str(tmp_path/'out.wav'))
    kwargs=dict(target_duration_ms=1000,alignment_mode='safe')
    report=d.render_subtitle_dubbing(*args,**kwargs,review_only=True,verify_fit=True)
    row=report['rows'][0]
    assert row['status']=='fit' and row['actual_speed']<=1.3 and row['overflow_ms']==0
    assert sf.info(d.render_subtitle_dubbing(*args,**kwargs)).frames==24000
