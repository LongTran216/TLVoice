from types import SimpleNamespace as S
from vnvoice.recognition_evidence_audit import conflict_groups, conflict_review_labels

def cue(a,b): return S(start_ms=a,end_ms=b)
def row(w=""): return S(warning=w)

def test_connected_groups():
    assert conflict_groups([cue(8,12),cue(0,5),cue(4,9),cue(12,15),cue(20,30),cue(21,22)]) == ((1,2,0),(4,5))

def test_touching_invalid():
    assert conflict_groups([cue(0,2),cue(2,3),cue(1,1)]) == ()

def test_labels_keep_both_for_review():
    labels=conflict_review_labels([cue(0,4),cue(2,5),cue(5,6)],[row(),row("Câu rất ngắn"),row()])
    assert set(labels)=={0,1}
    assert "Ít cảnh báo khác" in labels[0]
    assert "Có cảnh báo khác" in labels[1]
    assert all("nghe đối chiếu" in v for v in labels.values())
