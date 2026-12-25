import wave
import numpy as np
import pytest
from vnvoice.video_tools import Cue
from vnvoice.speech_boundary_precision import refine_boundaries

@pytest.mark.parametrize('side',['head','tail'])
@pytest.mark.parametrize('background,expected',[(500,False),(100,True),(0,True)])
def test_background_veto(tmp_path,side,background,expected):
    pcm=np.resize(np.array([background,-background],dtype='<i2'),48000)
    pcm[8000:32000]=np.resize(np.array([500,-500],dtype='<i2'),24000)
    p=tmp_path/'a.wav'
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes(pcm.tobytes())
    cue=Cue(600,2000,'xin') if side=='head' else Cue(500,1900,'xin')
    rows,r=refine_boundaries([cue],p,[(8000,32000)])
    assert (rows[0].start_ms,rows[0].end_ms)==((500,2000) if expected else (cue.start_ms,cue.end_ms))
    assert r[f'background_{side}_veto']==int(not expected)
