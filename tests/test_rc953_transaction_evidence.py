import pytest
from vnvoice.mixed_review import MixedReview,timing_views
from vnvoice.review_workspace import ReviewRow
from vnvoice.video_tools import Cue
from vnvoice.cue_alignment import TimingProposal
from vnvoice.subtitle_transaction import plan_mixed

@pytest.mark.parametrize('kind',['content','timing','addition'])
def test_mismatched_display_cannot_commit(kind):
    cues=[Cue(0,1000,'original')]; r=MixedReview('key')
    values={'content':[(0,'new')],'timing':[TimingProposal(0,100,900)],'addition':[Cue(1100,1500,'extra')]}
    r.stage('key',kind,values[kind],[ReviewRow(0,1000,'wrong','wrong')])
    with pytest.raises(ValueError): r.plan(cues,[0],duration_ms=2000)

@pytest.mark.parametrize('kind',['content','timing'])
def test_stale_source_cannot_commit(kind):
    cues=[Cue(0,1000,'original')]; r=MixedReview('key')
    if kind=='content': r.stage('key',kind,[(0,'new')],[ReviewRow(0,1000,'original','new')])
    else:
        p=[TimingProposal(0,100,900)]; r.stage('key',kind,p,timing_views(cues,p))
    assert r.plan(cues,[0],duration_ms=2000)
    with pytest.raises(ValueError): r.plan([Cue(0,1000,'edited')],[0],duration_ms=2000)

@pytest.mark.parametrize('p',[TimingProposal(0,1.5,900),TimingProposal(0,True,900),TimingProposal(0,100,900.5)])
def test_non_integer_timing(p):
    with pytest.raises(ValueError): plan_mixed([Cue(0,1000,'original')],timing=[p])

def test_karaoke_injected_text_rejected():
    with pytest.raises(ValueError): plan_mixed([Cue(0,1000,'original')],content=[(0,r'{\k12}new')])

def test_unhashable_selection_rejected():
    with pytest.raises(ValueError): MixedReview('key').plan([], [[]])
