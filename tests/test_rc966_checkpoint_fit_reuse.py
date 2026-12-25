import shutil
import numpy as np
import soundfile as sf
import pytest
from vnvoice import service, subtitle_dubbing as d
from vnvoice.video_tools import Cue

pytestmark = pytest.mark.skipif(not shutil.which('ffmpeg'), reason='FFmpeg required')

@pytest.mark.parametrize('review',[True,False])
def test_checkpoint_cross_capacity(tmp_path,monkeypatch,review):
    pcm=.2*np.sin(np.arange(48000)*.04)
    monkeypatch.setattr(service,'synthesize',lambda text,out,**kw:sf.write(out,pcm,24000))
    calls=[]; original=d.run_audio_filter
    def counted(*a,**kw):
        calls.append(a[2]); return original(*a,**kw)
    monkeypatch.setattr(d,'run_audio_filter',counted)
    cues=[Cue(0,1600,'same'),Cue(1800,3400,'same')]
    ref=tmp_path/'ref.wav'; sf.write(ref,np.tile(pcm,2),24000)
    out=tmp_path/'out.wav'; cache=tmp_path/'cache'; report={}
    opts=dict(target_duration_ms=3800,prosody_source=str(ref),alignment_mode='strict',checkpoint_dir=cache,review_only=review,verify_fit=review,timing_out=report)
    result=d.render_subtitle_dubbing(cues,str(out),**opts)
    if review: report=result
    assert len(calls)==1
    assert report['fit_cross_capacity_reuses']==1
    assert len(list((cache/'fitted').glob('*.wav')))==2
    result=d.render_subtitle_dubbing(cues,str(out),**opts)
    if review: report=result
    assert len(calls)==1 and report['fit_cache_hits']==2

def test_checkpoint_smaller_slot(tmp_path,monkeypatch):
    pcm=.2*np.sin(np.arange(48000)*.04)
    monkeypatch.setattr(service,'synthesize',lambda text,out,**kw:sf.write(out,pcm,24000))
    r=d.render_subtitle_dubbing([Cue(0,1600,'same'),Cue(1800,3300,'same')],str(tmp_path/'out.wav'),target_duration_ms=3300,alignment_mode='strict',review_only=True,verify_fit=True,checkpoint_dir=tmp_path/'cache')
    assert r['fit_cross_capacity_reuses']==0
    assert r['rows'][1]['actual_speed']>r['rows'][0]['actual_speed']


def test_stale_first_pass_rejected(tmp_path):
    from vnvoice.media_integrity import source_signature
    src=tmp_path/'src.wav'; clip=tmp_path/'clip.wav'
    sf.write(src,np.full(26400,.2),24000)
    sf.write(clip,np.full(22000,.2),24000)
    stamp=source_signature(clip)
    exe=source_signature(d.require_executable('ffmpeg'))
    sf.write(clip,np.full(21000,.3),24000)
    with pytest.raises(RuntimeError,match='thay đổi'):
        d.fit_cached_audio(src,tmp_path,0,1.2,24000,1.3,24000,checkpoint_dir=tmp_path/'cache',first_pass=(clip,22000,stamp,exe))
    assert not list((tmp_path/'cache'/'fitted').glob('*.wav'))
