from vnvoice.video_tools import Cue
from vnvoice.conflict_review_apply import eligible_proposals,apply_review
import pytest

def proposal(x='old',y='new',a=100,b=500):
    return dict(start_ms=a,end_ms=b,expected_text=x,replacement_text=y,requires_review=True)

def test_batch_preserves_metadata_and_original():
    cues=[Cue(100,500,'old',17,18,False,'A'),Cue(600,900,'other')]
    p=[proposal(),proposal('other','second',600,900)]
    result=apply_review(cues,p,[0,1])
    assert result==[Cue(100,500,'new',17,18,False,'A'),Cue(600,900,'second')]
    assert cues[0].text=='old'

def test_stale_ambiguous_and_duplicate():
    c=Cue(100,500,'old')
    assert eligible_proposals([c],[proposal(),proposal(y='different')])==[]
    assert eligible_proposals([c,c],[proposal()])==[]
    assert eligible_proposals([c],[proposal(x='stale')])==[]
    assert eligible_proposals([c],[proposal(),proposal()])==[(0,'old','new')]

def test_karaoke_and_invalid_selection():
    assert not eligible_proposals([Cue(100,500,'old',karaoke=True)],[proposal()])
    with pytest.raises(ValueError): apply_review([Cue(100,500,'old')],[proposal()],[0,0])

def test_no_selection():
    c=Cue(100,500,'old'); assert apply_review([c],[proposal()],[])==[c]
