import wave
from vnvoice.video_tools import Cue
from vnvoice.final_timing_audit import audit_final_timing
from vnvoice.recognition_report import recognition_diagnostics, diagnostic_issues


def pcm(tmp_path):
    p=tmp_path/'source.wav'
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes(b'\0\0'*32000)
    return p


def test_partial_overlap_invalid(tmp_path):
    rows=[Cue(100,900,'A'),Cue(500,1000,'B'),Cue(1500,2500,'C'),Cue(1100,1400,'D')]
    result=audit_final_timing(rows,pcm(tmp_path),[(1600,16000)])
    assert result['status']=='partial'
    assert result['checked_rows']==1
    assert result['skipped_overlap']==2
    assert result['skipped_invalid']==1
    d=recognition_diagnostics({'timecode_intelligence':{'final_timing_audit':result}})
    assert len(diagnostic_issues(d))==3


def test_no_vad(tmp_path):
    result=audit_final_timing([Cue(100,900,'A')],pcm(tmp_path),[])
    assert result['vad_available']==0
    assert len(diagnostic_issues({'final_timing_audit':result}))==1


def test_truncated_pcm(tmp_path):
    p=pcm(tmp_path); p.write_bytes(p.read_bytes()[:-20000])
    result=audit_final_timing([Cue(1000,1900,'A')],p,[(16000,30400)])
    assert result['status']=='partial' and result['incomplete_reads']==1


def test_partial_keeps_prior_warning():
    d={'final_timing_audit':{'status':'partial','skipped_invalid':1},'speech_boundary_precision':{'unresolved_tail_count':1}}
    assert len(diagnostic_issues(d))==3
