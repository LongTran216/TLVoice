from types import SimpleNamespace as S
from vnvoice.recognition_evidence_audit import overlap_hints, audit_existing

def cue(a,b,t="你好"):
    return S(start_ms=a,end_ms=b,text=t)

def test_overlap_nested_unsorted():
    assert overlap_hints([cue(40,60),cue(0,100),cue(10,20),cue(100,120)]) == {0,1,2}

def test_touching_and_empty():
    assert overlap_hints([cue(0,100),cue(100,200),cue(50,50)]) == set()

def test_existing_rows():
    cues=[cue(0,1000),cue(1500,1780,"다음 영상에서 만나요")]
    assert {i for i,_ in audit_existing(cues,"zh")} == {2}
    assert cues[1].text == "다음 영상에서 만나요"
