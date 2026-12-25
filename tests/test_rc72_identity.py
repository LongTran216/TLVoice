from vnvoice.speaker_identity import reconcile_groups
from vnvoice.speaker_quality import CueAssessment
from vnvoice.speech_timing import SpeechTiming
from vnvoice.voice_classifier import LABELS, UNKNOWN
from vnvoice.speaker_refinement import merge_similar


def fixture():
    r=[(i*2000,i*2000+1500) for i in range(4)]
    a=[CueAssessment('A',.95,False,False)]*4
    v=[(LABELS[0],.94)]*3+[(UNKNOWN,.6)]
    t=[SpeechTiming(x,y,1200,1,()) for x,y in r]
    return r,a,v,t


def test_profile_fills_only_supported_unknown():
    r,a,v,t=fixture()
    out,p=reconcile_groups(r,a,v,t)
    assert p['A'][0]==LABELS[0] and out[-1][0]==LABELS[0]


def test_conflicting_group_refused():
    r,a,v,t=fixture();v[1]=(LABELS[1],.99)
    out,p=reconcile_groups(r,a,v,t)
    assert not p and all(x[0]==UNKNOWN for x in out)


def test_no_duplicate_votes():
    r,a,v,t=fixture();r[:3]=[r[0]]*3
    out,p=reconcile_groups(r,a,v,t)
    assert not p and out[-1][0]==UNKNOWN


def test_overlap_and_missing_vad():
    r,a,v,t=fixture();a[-1]=CueAssessment('A',.95,False,True)
    assert reconcile_groups(r,a,v,t)[0][-1][0]==UNKNOWN
    r,a,v,t=fixture();t[-1]=None
    assert reconcile_groups(r,a,v,t)[0][-1][0]==UNKNOWN


def test_secondary_veto():
    turns=[[0,1000,'A'],[2000,3000,'B']]
    primary={'A':[[1,0]]*2,'B':[[1,0]]*2}
    secondary={'A':[[1,0]]*2,'B':[[0,1]]*2}
    assert merge_similar(turns,primary)[1]==1
    assert merge_similar(turns,primary,secondary_embeddings=secondary)[1]==0
    assert merge_similar(turns,primary,secondary_embeddings={})[1]==0
    assert merge_similar(turns,primary,secondary_embeddings=primary)[1]==1
