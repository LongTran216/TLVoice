import wave
import numpy as np
import pytest
from vnvoice.video_tools import Cue
from vnvoice.subtitle_ai import refine_cues_with_audio
from vnvoice.final_timing_audit import audit_final_timing
from vnvoice.timecode_intelligence import trim_digital_tails
from vnvoice.recognition_report import recognition_diagnostics, diagnostic_issues

@pytest.fixture
def audio(tmp_path):
    def make(quiet=False):
        p=tmp_path/'source.wav'; x=np.zeros(48000,dtype='<i2'); x[8000:16000]=1800
        if quiet: x[28800]=1
        with wave.open(str(p),'wb') as f:
            f.setparams((1,2,16000,0,'NONE','')); f.writeframes(x.tobytes())
        return p
    return make

def test_long_tail_precise(audio):
    cue=Cue(500,2000,'xin chào',speaker='A'); report={}
    assert refine_cues_with_audio([cue],audio(),'precise',report=report)==[Cue(500,1040,'xin chào',speaker='A')]
    assert report['digital_tail_trim_ms']==960
    assert trim_digital_tails([cue],audio())==[Cue(500,1040,'xin chào',speaker='A')]

def test_final_audit_detects_tail_without_mutation(audio):
    rows=[Cue(500,2000,'xin chào')]; r=audit_final_timing(rows,audio(),[(8000,16000)])
    assert r['tail_candidates']==r['digital_tail_candidates']==1
    assert rows==[Cue(500,2000,'xin chào')]
    d=recognition_diagnostics({'timecode_intelligence':{'final_timing_audit':r}})
    assert any('cuối' in msg for _,_,msg in diagnostic_issues(d))

def test_quiet_sample_preserved(audio):
    cue=Cue(500,2000,'xin chào')
    assert refine_cues_with_audio([cue],audio(True),'precise')[0].end_ms==1841

@pytest.mark.parametrize('reverse',[False,True])
def test_overlap_protected(audio,reverse):
    rows=[Cue(500,2000,'a'),Cue(1500,2300,'b')]
    if reverse: rows.reverse()
    assert refine_cues_with_audio(rows,audio(),'precise')==rows
    assert trim_digital_tails(rows,audio())==rows

def test_balanced_unchanged(audio):
    rows=[Cue(500,2000,'a')]
    assert refine_cues_with_audio(rows,audio(),'balanced')==rows

def test_karaoke_unchanged(audio):
    rows=[Cue(500,2000,'a',karaoke=True)]
    assert refine_cues_with_audio(rows,audio(),'precise')==rows
