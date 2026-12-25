import wave
import numpy as np
import pytest
from vnvoice.video_tools import Cue
from vnvoice.speech_boundary_precision import refine_boundaries, _continuous_edge

@pytest.mark.parametrize('side', ['head','tail','long_tail','prefix'])
@pytest.mark.parametrize('variation', [0, 500])
def test_dc_offset_is_not_acoustic_evidence(tmp_path,side,variation):
    p=tmp_path/'a.wav'; pcm=np.zeros(48000,dtype='<i2')
    pcm[8000:32000]=1800+variation*np.resize(np.array([1,-1]),24000)
    cue, expected = {'head':(Cue(600,2000,'a'),(500,2000)), 'tail':(Cue(500,1900,'a'),(500,2000)), 'long_tail':(Cue(500,1400,'a'),(500,2000)), 'prefix':(Cue(250,2000,'a'),(500,2000))}[side]
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes(pcm.tobytes())
    rows,r=refine_boundaries([cue],p,[(8000,32000)],source_edges={0:(500,2000)})
    assert (rows[0].start_ms,rows[0].end_ms)==(expected if variation else (cue.start_ms,cue.end_ms))
    assert rows[0].text==cue.text

@pytest.mark.parametrize('amplitude,expected',[(0,False),(5,False),(500,True)])
def test_variation_with_bias(amplitude,expected):
    x=(2000+amplitude*np.sin(np.arange(1600)*2*np.pi/80)).astype(np.int16)
    assert _continuous_edge(x)==expected
