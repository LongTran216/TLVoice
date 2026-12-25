import wave
import numpy as np
from vnvoice.video_tools import Cue
from vnvoice.speech_boundary_precision import refine_boundaries
from vnvoice.final_timing_audit import audit_final_timing

def source(tmp_path, gap=False):
    p=tmp_path/'voice.wav'; x=np.zeros(32000,dtype='<i2'); x[8000:19200]=np.resize(np.array([1800,-1800],dtype=np.int16),len(x[8000:19200]))
    if gap: x[8800:9280]=0
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes(x.tobytes())
    return p

def test_late_onset(tmp_path):
    c=Cue(620,1200,'xin chào',speaker='A')
    out,r=refine_boundaries([c],source(tmp_path),[(8000,19200)])
    assert out[0].start_ms==500 and out[0].end_ms==1200 and out[0].speaker=='A'
    assert r['head_extended']==1 and r['head_extension_ms']==120

def test_long_head_unresolved(tmp_path):
    c=Cue(750,1200,'a'); out,r=refine_boundaries([c],source(tmp_path),[(8000,19200)])
    assert out==[c] and r['unresolved_onset_count']==1

def test_gap_blocks_extension(tmp_path):
    c=Cue(620,1200,'a'); out,r=refine_boundaries([c],source(tmp_path,True),[(8000,19200)])
    assert out==[c] and r['unresolved_onset_count']==1

def test_neighbour_blocks_extension(tmp_path):
    rows=[Cue(620,1200,'a'),Cue(400,550,'b')]
    out,r=refine_boundaries(rows,source(tmp_path),[(8000,19200)])
    assert out[0]==rows[0] and r['unresolved_onset_count']>=1

def test_audit_read_only(tmp_path):
    c=Cue(620,1200,'a'); r=audit_final_timing([c],source(tmp_path),[(8000,19200)])
    assert r['onset_candidates']==1 and c.start_ms==620

def test_no_vad_no_extension(tmp_path):
    c=Cue(620,1200,'a'); out,r=refine_boundaries([c],source(tmp_path),[])
    assert out==[c] and r['head_extended']==0
