import numpy as np
import soundfile as sf
import pytest
from threading import Event
from vnvoice import subtitle_dubbing as d
from vnvoice.video_tools import Cue


def test_review_export_reuses_fit(tmp_path, monkeypatch):
    import vnvoice.service
    calls=[]
    def synth(text,out,voice=''):
        calls.append('tts'); sf.write(out,np.full(26400,.2),24000)
    def filt(src,dst,tempo,rate,cancel=None):
        calls.append(tempo); sf.write(dst,np.full(int(sf.info(src).frames/tempo),.2),rate)
    monkeypatch.setattr(vnvoice.service,'synthesize',synth)
    monkeypatch.setattr(d,'run_audio_filter',filt)
    opts=dict(target_duration_ms=1000,alignment_mode='safe',checkpoint_dir=tmp_path/'cache')
    cues=[Cue(0,1000,'hello')]
    report=d.render_subtitle_dubbing(cues,'',review_only=True,verify_fit=True,**opts)
    assert report['fit_cache_misses']==1
    assert calls==['tts',1.1]
    output=d.render_subtitle_dubbing(cues,str(tmp_path/'out.wav'),**opts)
    assert calls==['tts',1.1]
    assert sf.info(output).frames==24000
    report=d.render_subtitle_dubbing(cues,'',review_only=True,verify_fit=True,**opts)
    assert report['fit_cache_hits']==1

@pytest.mark.parametrize('change',['capacity','content','corrupt','valid_corrupt'])
def test_cache_invalidation(tmp_path,monkeypatch,change):
    src=tmp_path/'input.wav'; sf.write(src,np.full(26400,.2),24000)
    calls=[]
    def filt(src,dst,tempo,rate,cancel=None):
        calls.append(tempo); sf.write(dst,np.full(int(sf.info(src).frames/tempo),.2),rate)
    monkeypatch.setattr(d,'run_audio_filter',filt)
    cache=tmp_path/'cache'; stats=dict(fit_cache_hits=0,fit_cache_misses=0)
    d.fit_cached_audio(src,tmp_path,0,1.1,24000,1.3,24000,checkpoint_dir=cache,stats=stats)
    if change=='content': sf.write(src,np.full(26400,.3),24000)
    if change=='corrupt': next((cache/'fitted').glob('*.wav')).write_bytes(b'bad')
    if change=='valid_corrupt': sf.write(next((cache/'fitted').glob('*.wav')),np.full(24000,.4),24000)
    d.fit_cached_audio(src,tmp_path,1,1.1,25000 if change=='capacity' else 24000,1.3,24000,checkpoint_dir=cache,stats=stats)
    assert len(calls)==2 and stats['fit_cache_misses']==2


def test_no_cache_for_overflow(tmp_path,monkeypatch):
    src=tmp_path/'input.wav'; sf.write(src,np.full(26400,.2),24000)
    monkeypatch.setattr(d,'run_audio_filter',lambda src,dst,tempo,rate,cancel=None:sf.write(dst,np.full(26400,.2),rate))
    d.fit_cached_audio(src,tmp_path,0,1.1,24000,1.1,24000,checkpoint_dir=tmp_path/'cache')
    assert not list((tmp_path/'cache'/'fitted').glob('*.wav'))


def test_cancel_cache(tmp_path):
    e=Event(); e.set()
    with pytest.raises(InterruptedError): d.fit_cached_audio(tmp_path/'missing',tmp_path,0,1.1,24000,1.3,24000,e,tmp_path/'cache')
    assert not (tmp_path/'cache').exists()


def test_real_ffmpeg_cache(tmp_path):
    src=tmp_path/'source.wav'
    sf.write(src,.2*np.sin(np.arange(28800)*.12),24000,subtype='PCM_16')
    stats=dict(fit_cache_hits=0,fit_cache_misses=0)
    opts=dict(checkpoint_dir=tmp_path/'cache',stats=stats)
    first,tempo=d.fit_cached_audio(src,tmp_path,0,1.2,24000,1.3,24000,**opts)
    second,tempo2=d.fit_cached_audio(src,tmp_path,1,1.2,24000,1.3,24000,**opts)
    assert tempo==tempo2 and first.read_bytes()==second.read_bytes()
    assert not d.measured_overflow(second,24000,24000)
    assert stats==dict(fit_cache_hits=1,fit_cache_misses=1)


def test_prune_only_managed_files(tmp_path):
    def entry(ch):
        p=tmp_path/(ch*64+'-0x1.2p+0-'+ch*64+'.wav'); p.write_bytes(b'123'); return p
    a,b=entry('a'),entry('b'); user=tmp_path/'user.wav'; user.write_bytes(b'abc')
    d.prune_fitted_cache(tmp_path,b,max_bytes=3,max_entries=1)
    assert not a.exists() and b.exists() and user.exists()
