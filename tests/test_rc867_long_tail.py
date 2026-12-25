import wave
import numpy as np
import pytest
from vnvoice.video_tools import Cue
from vnvoice.speech_boundary_precision import refine_boundaries

@pytest.mark.parametrize('edge,span,gap,neighbor,expected',[
    (2000,(500,2000),False,2200,2000),
    (None,(500,2000),False,2200,1400),
    (2500,(500,2000),False,2700,1400),
    (2000,(500,2000),True,2200,1400),
    (2000,(500,2000),False,1800,1400),
    (2000,(420,2000),False,2200,1400),
    (2300,(500,2300),False,2600,1400),
])
def test_long_tail(tmp_path,edge,span,gap,neighbor,expected):
    p=tmp_path/'a.wav'; data=np.zeros(48000,dtype='<i2'); data[span[0]*16:span[1]*16]=np.resize(np.array([1800,-1800],dtype=np.int16),(span[1]-span[0])*16)
    if gap: data[1600*16:1620*16]=0
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes(data.tobytes())
    cue=Cue(500,1400,'xin chào',speaker='A'); other=Cue(neighbor,2900,'tiếp theo')
    rows,r=refine_boundaries([cue,other],p,[(span[0]*16,span[1]*16)],source_edges={0:(500,edge)} if edge else {})
    assert rows[0].end_ms==expected
    assert rows[0].text==cue.text and rows[0].speaker=='A'
    assert r['long_tail_extended']==int(expected>1400)
    assert r['long_tail_extension_ms']==expected-1400
