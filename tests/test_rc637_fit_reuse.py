import numpy as np
import soundfile as sf
import pytest
import shutil
from vnvoice import service, subtitle_dubbing as d
from vnvoice.video_tools import Cue

pytestmark = pytest.mark.skipif(not shutil.which('ffmpeg'), reason='FFmpeg required')

@pytest.mark.parametrize('review',[True,False])
def test_identical_fits_reused(tmp_path, monkeypatch, review):
    pcm = .2*np.sin(np.arange(48000)*.04)
    monkeypatch.setattr(service,'synthesize',lambda text,out,**kw: sf.write(out,pcm,24000))
    calls=[]
    original=d.fit_cached_audio
    def counted(*a,**kw):
        calls.append(a[2]); return original(*a,**kw)
    monkeypatch.setattr(d,'fit_cached_audio',counted)
    report={}
    out=tmp_path/'out.wav'
    result=d.render_subtitle_dubbing([Cue(0,1000,'same'),Cue(1000,2000,'same')],str(out),target_duration_ms=2000,review_only=review,verify_fit=review,alignment_mode='strict',timing_out=report)
    if review: report=result
    assert calls==[0]
    assert report['fit_task_reuses']==1
    assert report['rows'][0]['actual_speed']==report['rows'][1]['actual_speed']
    if not review:
        pcm,_=sf.read(out,dtype='int16')
        assert np.array_equal(pcm[:24000],pcm[24000:])


def test_distinct_capacity_not_reused(tmp_path,monkeypatch):
    monkeypatch.setattr(service,'synthesize',lambda text,out,**kw: sf.write(out,.2*np.sin(np.arange(48000)*.04),24000))
    report=d.render_subtitle_dubbing([Cue(0,1000,'same'),Cue(1000,2100,'same')],str(tmp_path/'out.wav'),target_duration_ms=2100,review_only=True,verify_fit=True,alignment_mode='strict')
    assert report['fit_task_reuses']==0
