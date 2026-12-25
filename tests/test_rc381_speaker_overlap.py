from vnvoice.speaker_identity import reconcile_groups, binary_context_decisions
from vnvoice.speaker_quality import CueAssessment
from vnvoice.speech_timing import SpeechTiming
from vnvoice.voice_classifier import LABELS, UNKNOWN

def data():
    r=[(0,1500),(2000,3500),(4000,4700),(5000,6500),(2100,3400)]
    a=[CueAssessment(s,.96,False,False) for s in ['A','A','A','A','B']]
    v=[(LABELS[0],p) for p in [.97,.96,.81,.98]]+[(LABELS[1],.98)]
    t=[SpeechTiming(x,y,y-x,1,()) for x,y in r]
    return r,a,v,t

def test_overlapping_cross_speaker_cue_cannot_anchor_context():
    r,a,v,t=data(); d,p=binary_context_decisions(r,a,v,t)
    assert 'A' not in p
    assert d[2][0][0]==UNKNOWN

def test_group_votes_exclude_conflicting_intervals():
    r,a,v,t=data(); d,p=reconcile_groups(r,a,v,t)
    assert 'A' not in p
    assert d[1][0]==d[4][0]==UNKNOWN
    assert d[0]==v[0]

def test_touching_intervals_do_not_invalidate_anchors():
    r,a,v,t=data(); r[4]=(6500,7800); t[4]=SpeechTiming(6500,7800,1300,1,())
    d,p=binary_context_decisions(r,a,v,t)
    assert d[2][1]=='context_corroborated'

def test_turn_vote_cannot_restore_cross_speaker_overlap():
    r,a,v,t=data(); v[1]=(LABELS[0],.81)
    d,_=binary_context_decisions(r,a,v,t,turn_votes={1:(LABELS[0],.91)})
    assert d[1][0][0]==UNKNOWN
