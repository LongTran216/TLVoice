import shutil
import numpy as np
import soundfile as sf
import pytest
from vnvoice import service, subtitle_dubbing as d
from vnvoice.video_tools import Cue

pytestmark = pytest.mark.skipif(not shutil.which('ffmpeg'), reason='FFmpeg required')

@pytest.mark.parametrize('review', [True, False])
def test_first_pass_reused_for_different_slots(tmp_path, monkeypatch, review):
    pcm = .2*np.sin(np.arange(48000)*.04)
    monkeypatch.setattr(service, 'synthesize', lambda text,out,**kw: sf.write(out,pcm,24000))
    calls=[]
    original=d.run_audio_filter
    def counted(*a,**kw):
        calls.append(a[2]); return original(*a,**kw)
    monkeypatch.setattr(d,'run_audio_filter',counted)
    report={}
    out=tmp_path/'out.wav'
    ref=tmp_path/'ref.wav'
    sf.write(ref,np.tile(pcm,2),24000)
    cues=[Cue(0,1600,'same'),Cue(1800,3400,'same')]
    r=d.render_subtitle_dubbing(cues,str(out),target_duration_ms=3800,prosody_source=str(ref),alignment_mode='strict',review_only=review,verify_fit=review,timing_out=report)
    if review: report=r
    assert report["fit_cross_capacity_reuses"]==1, (report,calls)
    assert len(calls)==1
    assert report['rows'][0]['actual_speed']==report['rows'][1]['actual_speed']==1.25
    if not review:
        data,_=sf.read(out,dtype='int16')
        assert np.any(data[:43200]) and np.any(data[43200:86400])


def test_smaller_slot_still_requires_own_fit(tmp_path,monkeypatch):
    pcm=.2*np.sin(np.arange(48000)*.04)
    monkeypatch.setattr(service,'synthesize',lambda text,out,**kw: sf.write(out,pcm,24000))
    r=d.render_subtitle_dubbing([Cue(0,1600,'same'),Cue(1800,3300,'same')],str(tmp_path/'out.wav'),target_duration_ms=3300,alignment_mode='strict',review_only=True,verify_fit=True)
    assert r['fit_cross_capacity_reuses']==0
    assert r['rows'][1]['actual_speed']>r['rows'][0]['actual_speed']
