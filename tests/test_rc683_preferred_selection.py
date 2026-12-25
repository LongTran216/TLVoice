from types import SimpleNamespace
from vnvoice.review_workspace import ReviewRow, preferred_selection
from vnvoice.recognition_evidence_audit import acoustic_priorities

def test_preferred_full_valid_and_warned_excluded():
    rows=[ReviewRow(0,1000,'','a'),ReviewRow(1000,2000,'','b','warning')]
    assert preferred_selection(rows,lambda ids: None)==({0},False)

def test_preferred_validates_cross_type_and_priority():
    rows=[ReviewRow(0,1000,'','a'),ReviewRow(0,1000,'','b'),ReviewRow(2000,3000,'','c')]
    def validate(ids):
        if 0 in ids and 1 in ids: raise ValueError('conflict')
    assert preferred_selection(rows,validate,{1:1.0})==({1,2},False)
    assert preferred_selection(rows,validate,{1:1.0},max_checks=1)==({1},True)

def test_priority_validated_speech_union():
    cues=[SimpleNamespace(start_ms=0,end_ms=1000),SimpleNamespace(start_ms=1000,end_ms=2000)]
    assert acoustic_priorities(cues,[(0,750),(1500,2000)],2000)=={0:.75,1:.5}
    assert acoustic_priorities(cues,[(0,1000),(500,2000)],2000)=={}
    assert acoustic_priorities(cues,None,2000)=={}

def test_preferred_real_mixed_transaction():
    from vnvoice.mixed_review import MixedReview
    from vnvoice.video_tools import Cue
    from vnvoice.cue_alignment import TimingProposal
    cues=[Cue(0,1000,'old'),Cue(2000,3000,'next')]
    review=MixedReview('key')
    review.stage('key','content',[(0,'new')],[ReviewRow(0,1000,'old','new')])
    review.stage('key','timing',[TimingProposal(0,100,900)],[ReviewRow(0,1000,'','time')])
    review.stage('key','addition',[Cue(1200,1600,'extra')],[ReviewRow(1200,1600,'','extra')])
    rows=[p.view for p in review.proposals()]
    validate=lambda ids:review.plan(cues,ids,duration_ms=4000)
    picks,limited=preferred_selection(rows,validate,{2:1})
    assert picks=={0,2} and not limited
    assert [c.text for c in validate(sorted(picks))[1]]==['new','extra','next']
