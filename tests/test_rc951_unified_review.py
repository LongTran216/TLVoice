import pytest
from vnvoice.video_tools import Cue
from vnvoice.conflict_review_apply import resolve_insertions

def test_one_step_review():
    cues=[Cue(100,500,'old',17,18,False,'A'),Cue(600,900,'other')]
    p=[dict(start_ms=100,end_ms=500,expected_text='old',replacement_text='new',requires_review=True)]
    assert resolve_insertions(cues,p,[0,1],[0])==[Cue(100,500,'new',17,18,False,'A'),cues[1]]
    assert resolve_insertions(cues,p,[0],[])==[cues[0]]
    assert cues[0].text=='old'
    for selected,alts in [([1],[0]),([0],[1]),([0,0],[]),([True],[])]:
        with pytest.raises(ValueError): resolve_insertions(cues,p,selected,alts)
    with pytest.raises(ValueError): resolve_insertions(cues,[],[0],[0])
