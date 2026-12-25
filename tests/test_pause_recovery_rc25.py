import numpy as np
import soundfile as sf
from vnvoice.subtitle_dubbing import compress_digital_pauses, render_subtitle_dubbing
from vnvoice.video_tools import Cue

def test_internal_pause_preserves_all_nonzero(tmp_path):
    x=np.r_[np.full(24000,100),np.zeros(24000),np.full(24000,-200)].astype('int16')
    a=tmp_path/'a.wav'; b=tmp_path/'b.wav'; sf.write(a,x,24000)
    assert compress_digital_pauses(a,b,12000)==60000
    y,_=sf.read(b,dtype='int16'); assert np.array_equal(x[x!=0],y[y!=0]); assert (y==0).sum()==12000

def test_short_pause_and_quiet_speech_not_removed(tmp_path):
    x=np.r_[np.ones(24000),np.zeros(7200),np.ones(24000)].astype('int16')
    a=tmp_path/'a.wav'; b=tmp_path/'b.wav'; sf.write(a,x,24000)
    assert compress_digital_pauses(a,b,24000)==len(x); assert not b.exists()

def test_review_recovers_internal_pause(tmp_path,monkeypatch):
    import vnvoice.service
    from vnvoice import subtitle_dubbing as d
    import shutil
    x=np.r_[np.full(36000,3000),np.zeros(25680),np.full(36000,3000)].astype('int16')
    monkeypatch.setattr(vnvoice.service,'synthesize',lambda text,out,voice='':sf.write(out,x,24000))
    monkeypatch.setattr(d,'run_audio_filter',lambda src,dst,tempo,rate,cancel=None:shutil.copyfile(src,dst))
    r=render_subtitle_dubbing([Cue(0,2910,'a')],str(tmp_path/'out.wav'),target_duration_ms=2910,alignment_mode='safe',review_only=True)['rows'][0]
    assert r['status']=='recovered' and r['pause_removed_ms']>=280 and r['required_speed']<=1.3

def test_off_review_allows_overlap(tmp_path,monkeypatch):
    import vnvoice.service
    monkeypatch.setattr(vnvoice.service,'synthesize',lambda text,out,voice='':sf.write(out,np.full(36000,.2),24000))
    r=render_subtitle_dubbing([Cue(0,1000,'a'),Cue(1000,2000,'b')],str(tmp_path/'out.wav'),target_duration_ms=3000,alignment_mode='off',review_only=True)
    # RC116 deliberately warns about overlap even when off-mode permits render.
    assert all(row['status']=='review' and row['actual_speed']==1.0 and 498<=row['overlap_ms']<=500 for row in r['rows'])
    out=render_subtitle_dubbing([Cue(0,1000,'a'),Cue(1000,2000,'b')],str(tmp_path/'out.wav'),target_duration_ms=3000,alignment_mode='off')
    assert sf.info(out).frames==72000

def test_render_recovered_pause_real_ffmpeg(tmp_path,monkeypatch):
    import vnvoice.service
    from vnvoice import subtitle_dubbing as d
    import shutil
    import pytest
    if not shutil.which('ffmpeg'): pytest.skip('ffmpeg unavailable')
    t=np.arange(36000)/24000
    speech=np.round(np.sin(t*2*np.pi*220)*5000).astype('int16')
    x=np.r_[speech,np.zeros(25680,dtype='int16'),speech]
    monkeypatch.setattr(vnvoice.service,'synthesize',lambda text,out,voice='':sf.write(out,x,24000))
    original=d.run_audio_filter
    def filt(src,dst,tempo,rate,cancel=None):
        if tempo==1: shutil.copyfile(src,dst)
        else: original(src,dst,tempo,rate,cancel)
    monkeypatch.setattr(d,'run_audio_filter',filt)
    out=d.render_subtitle_dubbing([Cue(0,2910,'a')],str(tmp_path/'out.wav'),target_duration_ms=2910,alignment_mode='safe')
    assert sf.info(out).frames==69840
