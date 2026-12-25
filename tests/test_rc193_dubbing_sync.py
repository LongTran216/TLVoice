import hashlib
import numpy as np
import soundfile as sf
import pytest
from vnvoice import subtitle_dubbing as d
from vnvoice.video_tools import Cue

@pytest.mark.parametrize('tail,expected', [(0,0),(1,12)])
def test_open_overflow_preserves_cursor(tmp_path,tail,expected):
    p=tmp_path/'voice.wav'
    sf.write(p,np.r_[np.full(100,1000,dtype=np.int16),np.full(12,tail,dtype=np.int16)],24000)
    with sf.SoundFile(p) as f:
        f.seek(7)
        assert d.measured_overflow_open(f,100,24000)==expected
        assert f.tell()==7
        assert d.measured_overflow(p,100,24000)==expected

@pytest.mark.parametrize('mode,starts', [('custom',[0,1000]),('off',[0,250])])
def test_render_gain_and_samples(tmp_path,mode,starts):
    cache=tmp_path/'cache'; cache.mkdir()
    cues=[Cue(start,start+500,str(i)) for i,start in enumerate(starts)]
    data=[np.full(12000,32000,dtype=np.int16),np.full(12000,-31000,dtype=np.int16)]
    for cue,pcm in zip(cues,data):
        key=hashlib.sha256(repr(('18.0rc6-onnx',cue.text,'',1.0,None)).encode()).hexdigest()
        sf.write(cache/(key+'.wav'),pcm,24000)
    out=tmp_path/'out.wav'; report={}
    d.render_subtitle_dubbing(cues,str(out),target_duration_ms=2000,alignment_mode=mode,checkpoint_dir=cache,timing_out=report)
    expected=np.zeros(48000,dtype=np.float32)
    for start,pcm in zip(starts,data):
        a=start*24; expected[a:a+len(pcm)]+=pcm.astype(np.float32)/32768
    expected*=min(1.,.98/float(np.max(np.abs(expected))))
    reference=tmp_path/'reference.wav'; sf.write(reference,expected,24000,subtype='PCM_16')
    assert np.array_equal(sf.read(out,dtype='int16')[0],sf.read(reference,dtype='int16')[0])
    assert len(report['rows'])==2
