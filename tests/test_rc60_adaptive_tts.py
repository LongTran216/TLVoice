import numpy as np
import soundfile as sf
from vnvoice.video_tools import Cue
from vnvoice import subtitle_dubbing as d
from vnvoice.timeline_math import visible_peak_indices


def test_audio_only_same_start(tmp_path, monkeypatch):
    import vnvoice.service
    monkeypatch.setattr(vnvoice.service, 'synthesize', lambda text,out,voice='': sf.write(out,np.full(24000,.2),24000))
    monkeypatch.setattr(d,'run_audio_filter',lambda src,dst,tempo,rate,cancel=None: sf.write(dst,sf.read(src)[0],rate))
    out=d.render_subtitle_dubbing([Cue(0,500,'a'),Cue(0,500,'b')],str(tmp_path/'out.wav'))
    assert sf.info(out).frames==54000
    samples,_=sf.read(out)
    assert np.all(samples[:48000]>.1)


def test_waveform_viewport_equivalence():
    import random
    r=random.Random(60)
    for _ in range(500):
        n=r.randrange(1,10000); a=r.randrange(1000); b=a+r.randrange(1,10000)
        l=r.randrange(-1000,12000); h=l+r.randrange(1000)
        expected=[i for i in range(n) if l<=a+i*(b-a)/n<=h]
        actual=[i for i in visible_peak_indices(n,a,b,l,h) if l<=a+i*(b-a)/n<=h]
        assert expected==actual


def test_waveform_zoom_bound():
    assert len(visible_peak_indices(100000,0,100000,50000,51000)) <= 1004
