import wave
import numpy as np
from vnvoice.video_tools import Cue
from vnvoice.speech_boundary_precision import refine_boundaries
from vnvoice.timecode_intelligence import trim_digital_tails

def wav(tmp_path, end=19200):
    p=tmp_path/'a.wav'; x=np.zeros(32000,dtype='<i2'); x[8000:end]=np.resize(np.array([1800,-1800],dtype=np.int16),len(x[8000:end]))
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes(x.tobytes())
    return p

def test_order_independent(tmp_path):
    p=wav(tmp_path); a=Cue(250,1050,'a'); b=Cue(1500,1800,'b')
    forward,_=refine_boundaries([a,b],p,[(8000,19200)])
    backward,_=refine_boundaries([b,a],p,[(8000,19200)])
    assert forward==backward[::-1] and forward[0].end_ms==1200

def test_nested_overlap(tmp_path):
    p=wav(tmp_path); rows=[Cue(0,1500,'outer'),Cue(100,200,'inner'),Cue(250,1050,'a')]
    assert refine_boundaries(rows,p,[(8000,19200)])[0]==rows

def test_vad_outside_source(tmp_path):
    p=wav(tmp_path,32000); rows=[Cue(500,1900,'a')]
    out,r=refine_boundaries(rows,p,[(8000,34000)])
    assert out[0].end_ms==2000 and r['tail_extended']==1

def test_partial_silent_tail(tmp_path):
    p=wav(tmp_path,18720); rows=[Cue(500,1050,'a')]
    # final 5ms silent block was previously ignored
    out,r=refine_boundaries(rows,p,[(8000,18800)])
    assert out==rows and r['unresolved_tail_count']==1

def test_fractional_budget(tmp_path):
    p=wav(tmp_path,19361); rows=[Cue(500,1050,'a')]
    out,r=refine_boundaries(rows,p,[(8000,19361)])
    assert out==rows and r['unresolved_tail_count']==1

def test_karaoke_unchanged(tmp_path):
    c=Cue(500,1600,'a',karaoke=True)
    assert trim_digital_tails([c],wav(tmp_path))==[c]
