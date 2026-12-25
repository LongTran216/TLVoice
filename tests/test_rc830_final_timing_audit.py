import wave
import numpy as np
import pytest
from threading import Event
from vnvoice.video_tools import Cue
from vnvoice.final_timing_audit import audit_final_timing
from vnvoice.recognition_report import recognition_diagnostics, diagnostic_issues

@pytest.fixture
def wav(tmp_path):
    p=tmp_path/'test.wav'; x=np.zeros(48000,dtype='<i2'); x[16000:32000]=np.resize(np.array([1800,-1800],dtype=np.int16),16000)
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes(x.tobytes())
    return p

def test_final_resolved(wav):
    r=audit_final_timing([Cue(1000,2000,'甲')],wav,[(16000,32000)])
    assert not any(r[k] for k in ('onset_candidates','tail_candidates','unresolved_onset_count','unresolved_tail_count'))
    d=recognition_diagnostics({'timecode_intelligence':{'speech_boundary_precision':{'unresolved_onset_count':1,'unresolved_tail_count':1},'final_timing_audit':r}})
    assert not diagnostic_issues(d)

def test_final_unresolved(wav):
    rows=[Cue(200,1400,'甲')]; r=audit_final_timing(rows,wav,[(16000,32000)])
    assert r['unresolved_onset_count']==r['unresolved_tail_count']==1
    assert rows==[Cue(200,1400,'甲')]
    assert len(diagnostic_issues({'final_timing_audit':r}))==2

def test_candidates_not_applied(wav):
    rows=[Cue(800,1900,'甲')]; r=audit_final_timing(rows,wav,[(16000,32000)])
    assert r['onset_candidates']==r['tail_candidates']==1
    assert rows==[Cue(800,1900,'甲')]

def test_cancel(wav):
    e=Event(); e.set()
    with pytest.raises(InterruptedError): audit_final_timing([Cue(800,1900,'甲')],wav,[],cancel=e)

def test_unavailable_preserves_previous_warning(tmp_path):
    r=audit_final_timing([Cue(100,200,'甲')],tmp_path/'missing.wav',[])
    assert r['status']=='unavailable'
    d=recognition_diagnostics({'timecode_intelligence':{'speech_boundary_precision':{'unresolved_onset_count':1},'final_timing_audit':r}})
    assert len(diagnostic_issues(d))==2

def test_unsupported_pcm(tmp_path):
    p=tmp_path/'unsupported.wav'
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,8000,0,'NONE','')); f.writeframes(b'\0'*16000)
    assert audit_final_timing([],p,[])['status']=='unavailable'
