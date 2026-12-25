import wave
import numpy as np
from vnvoice.video_tools import Cue
from vnvoice.ctc_alignment import refine_ctc
from vnvoice.speech_boundary_precision import refine_boundaries
from vnvoice.timecode_intelligence import select_ctc_regions
from vnvoice.recognition_report import recognition_diagnostics, diagnostic_issues

def audio(tmp_path):
    p=tmp_path/'source.wav'
    x=np.zeros(64000,dtype='<i2'); x[16000:32000]=np.resize(np.array([1800,-1800],dtype=np.int16),len(x[16000:32000]))
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes(x.tobytes())
    return p

def test_ctc_reversed_rows(tmp_path):
    p=audio(tmp_path); rows=[Cue(500,1500,'甲'),Cue(2000,3000,'乙')]
    align=lambda pcm,text:(600,1300) if text=='甲' else (600,1300)
    forward=refine_ctc(rows,p,align)
    assert forward!=rows
    assert refine_ctc(rows[::-1],p,align)==forward[::-1]

def test_nested_and_karaoke(tmp_path):
    rows=[Cue(500,2000,'甲'),Cue(800,1000,'乙'),Cue(1200,1500,'丙'),Cue(2500,3000,'丁',karaoke=True)]
    calls=[]
    assert refine_ctc(rows,audio(tmp_path),lambda *a:calls.append(a))==rows
    assert not calls

def test_large_onset_report(tmp_path):
    rows=[Cue(200,1900,'xin chào')]
    out,r=refine_boundaries(rows,audio(tmp_path),[])
    assert out==rows and r['unresolved_onsets']==[dict(row=0,start_ms=200,end_ms=1000)]
    d=recognition_diagnostics({'timecode_intelligence':{'speech_boundary_precision':r}})
    assert any('đầu câu' in msg for _,_,msg in diagnostic_issues(d))

def test_karaoke_not_selected():
    a=Cue(0,1000,'甲',karaoke=True); b=Cue(200,1000,'甲',karaoke=True)
    assert select_ctc_regions([a],[b])==(set(),0)

def test_adaptive_ctc_large_edges(tmp_path):
    from vnvoice.timecode_intelligence import ctc_boundary_margins
    p=audio(tmp_path); c=Cue(200,1400,'甲')
    _,r=refine_boundaries([c],p,[(16000,32000)])
    margins=ctc_boundary_margins(r)
    assert margins=={0:(880,680)}
    assert select_ctc_regions([c],[c],margins=margins)==({0},0)
    def align(pcm,text):
        assert len(pcm)==2080*16
        return (1000,2000)
    out=refine_ctc([c],p,align,margins=margins)
    assert (out[0].start_ms,out[0].end_ms)==(1000,2000)

def test_adaptive_ctc_neighbour_guard(tmp_path):
    rows=[Cue(200,1400,'甲'),Cue(1500,2500,'乙')]
    out=refine_ctc(rows,audio(tmp_path),lambda *_:(1000,2000),selected={0},margins={0:(880,680)})
    assert out==rows

def test_large_unbounded_tail_not_selected():
    from vnvoice.timecode_intelligence import ctc_boundary_margins
    assert ctc_boundary_margins({'unresolved_tails':[dict(row=0,start_ms=100,end_ms=3000)]})=={}
