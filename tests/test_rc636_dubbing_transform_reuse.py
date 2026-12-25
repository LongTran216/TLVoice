import numpy as np
import soundfile as sf
from vnvoice import service, subtitle_dubbing as d
from vnvoice.video_tools import Cue


def test_repeated_padding_and_pause_reuse(tmp_path, monkeypatch):
    pcm = np.concatenate([np.zeros(12000),np.full(12000,.2),np.zeros(24000),np.full(12000,.2),np.zeros(12000)])
    monkeypatch.setattr(service,'synthesize',lambda text,out,**kw: sf.write(out,pcm,24000))
    report = d.render_subtitle_dubbing([Cue(0,1000,'same'),Cue(1000,2000,'same')],str(tmp_path/'out.wav'),target_duration_ms=2000,review_only=True,alignment_mode='safe')
    assert report['base_task_reuses']==1
    assert report['padding_reuses']==1
    assert report['pause_reuses']==1
    assert report['rows'][0]['audio_ms']==report['rows'][1]['audio_ms']


def test_different_pause_budgets_not_reused(tmp_path, monkeypatch):
    pcm = np.concatenate([np.full(12000,.2),np.zeros(24000),np.full(12000,.2)])
    monkeypatch.setattr(service,'synthesize',lambda text,out,**kw: sf.write(out,pcm,24000))
    report = d.render_subtitle_dubbing([Cue(0,800,'same'),Cue(800,1800,'same')],str(tmp_path/'out.wav'),target_duration_ms=1800,review_only=True,alignment_mode='safe')
    assert report['padding_reuses']==1
    assert report['pause_reuses']==0
