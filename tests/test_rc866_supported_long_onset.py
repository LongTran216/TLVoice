import wave
import numpy as np
import pytest
from vnvoice.video_tools import Cue
from vnvoice.speech_boundary_precision import refine_boundaries

@pytest.mark.parametrize('spans,weak,expected', [([(16000,32000)],False,1000),([],False,0), ([(0,32000)],False,0), ([(16000,20000)],False,0), ([(16000,32000)],True,0), ([(16000,40000)],False,0)])
def test_long_prefix(tmp_path,spans,weak,expected):
    p=tmp_path/'a.wav'; data=np.zeros(48000,dtype='<i2'); data[16000:32000]=np.resize(np.array([1800,-1800],dtype=np.int16),len(data[16000:32000]))
    if weak: data[8000]=1
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes(data.tobytes())
    cue=Cue(0,2000,'xin chào',speaker='A'); other=Cue(2100,2900,'tiếp theo')
    rows,r=refine_boundaries([cue,other],p,spans)
    assert rows[0].start_ms==expected
    assert rows[0].end_ms==2000 and rows[0].text==cue.text and rows[0].speaker=='A'
    assert rows[1]==other
    assert r['long_onset_adjusted']==int(expected>0)
    assert r['long_onset_trim_ms']==expected
