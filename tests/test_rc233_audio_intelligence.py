import numpy as np
import soundfile as sf
import pytest
from vnvoice import subtitle_dubbing as d
from vnvoice.video_tools import Cue

@pytest.mark.parametrize('leading,trailing',[(0,0),(160000,170000),(1000,2000),(0,150000)])
def test_edge_scan_preserves_every_sample(tmp_path,leading,trailing):
    x=np.r_[np.zeros(leading,dtype='int16'),np.full(300000,500,dtype='int16'),np.zeros(trailing,dtype='int16')]
    x[leading+10000:leading+20000]=0
    source=tmp_path/'in.wav'; target=tmp_path/'out.wav'
    sf.write(source,x,24000)
    n=d.trim_digital_padding(source,target)
    expected=x[max(0,leading-960):min(len(x),leading+300000+960)]
    assert n==len(expected)
    actual=sf.read(target if target.exists() else source,dtype='int16')[0]
    np.testing.assert_array_equal(actual,expected)

def test_corrupt_cache_with_custom_voice_recovers(tmp_path,monkeypatch):
    import vnvoice.db, vnvoice.service
    ref=tmp_path/'ref.wav'; sf.write(ref,np.full(2400,.2),24000)
    monkeypatch.setattr(vnvoice.db,'get_voice',lambda name:{'reference_path':str(ref)})
    monkeypatch.setattr(vnvoice.service,'synthesize',lambda text,out,voice='':sf.write(out,np.full(2400,.2),24000))
    monkeypatch.setattr(d,'run_audio_filter',lambda src,dst,tempo,rate,cancel=None:sf.write(dst,np.full(2400,.2),rate))
    cache=tmp_path/'cache'; out=tmp_path/'out.wav'
    opts=dict(voice='sample',checkpoint_dir=cache,target_duration_ms=1000)
    d.render_subtitle_dubbing([Cue(0,500,'test')],str(out),**opts)
    entry=next(cache.glob('*.wav')); entry.write_bytes(b'corrupt')
    d.render_subtitle_dubbing([Cue(0,500,'test')],str(out),**opts)
    assert sf.info(entry).frames==2400
    assert sf.info(out).frames==24000

def test_short_tail_is_not_certified_as_silence():
    class ShortAudio:
        frames=24100
        subtype="PCM_16"
        def tell(self): return 42
        def seek(self,pos): self.pos=pos
        def read(self,n,dtype): return np.zeros(n-1,dtype='int16')
    f=ShortAudio()
    assert d.measured_overflow_open(f,24000,24000)==100
    assert f.pos==42
