from types import SimpleNamespace as S
from vnvoice.speaker_quality import assess_cues, combined_label, assessment_text

def turn(a,b,s): return S(start_ms=a,end_ms=b,speaker=s)
def cue(): return S(start_ms=0,end_ms=1000)

def test_sequential_second_voice():
    a=assess_cues([cue()],[turn(0,750,'A'),turn(750,1000,'B')], conservative=True)[0]
    assert a.ambiguous and not a.overlap
    assert combined_label(a,'Nam (ước lượng)',.99)==('Chưa rõ · Chưa xác định',0.)
    assert 'B' in assessment_text(a)

def test_short_boundary_noise():
    a=assess_cues([cue()],[turn(0,950,'A'),turn(950,1000,'B')])[0]
    assert not a.ambiguous
    assert combined_label(a,'Nam (ước lượng)',.95)==('A · Nam (ước lượng)',.95)

def test_overlap_rejected():
    a=assess_cues([cue()],[turn(0,1000,'A'),turn(900,1000,'B')])[0]
    assert a.overlap and combined_label(a,'Nam (ước lượng)',.99)[1]==0

def test_no_evidence():
    a=assess_cues([cue()],[])[0]
    assert combined_label(a,'Nữ (ước lượng)',.99)[0]=='Chưa rõ · Chưa xác định'
