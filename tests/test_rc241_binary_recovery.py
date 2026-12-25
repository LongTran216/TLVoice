import pytest
from vnvoice.speaker_identity import reconcile_binary
from vnvoice.speaker_quality import CueAssessment
from vnvoice.speech_timing import SpeechTiming
from vnvoice.voice_classifier import LABELS, UNKNOWN


def test_mixed_cluster_retains_independent_binary_votes():
    regions=[(0,2000),(3000,5000),(6000,8000)]
    a=[CueAssessment('A',.95,False,False)]*3
    r=[(LABELS[0],.98),(LABELS[1],.97),(UNKNOWN,.6)]
    t=[SpeechTiming(x,y,1500,1,()) for x,y in regions]
    assert reconcile_binary(regions,a,r,t)==([r[0],r[1],(UNKNOWN,0.)],{})

@pytest.mark.parametrize('assessment,flags,speech,score,expected',[
    (CueAssessment('Chưa rõ',None,True,False),(),1000,.95,LABELS[0]),
    (CueAssessment('A',.3,True,False),('leading_gap','trailing_gap'),1000,.95,LABELS[0]),
    (CueAssessment('A',.95,False,True),(),1000,.99,UNKNOWN),
    (CueAssessment('A',.95,False,False,('B',)),(),1000,.99,UNKNOWN),
    (CueAssessment('A',.95,False,False),('voice_conflict',),1000,.99,UNKNOWN),
    (CueAssessment('A',.95,False,False),('multiple_regions',),1000,.99,UNKNOWN),
    (CueAssessment('A',.95,False,False),(),500,.99,UNKNOWN),
    (CueAssessment('A',.95,False,False),(),1000,.84,UNKNOWN),
    (CueAssessment('A',.95,False,False),(),1000,float('nan'),UNKNOWN),
])
def test_binary_policy(assessment,flags,speech,score,expected):
    assert reconcile_binary([(0,2000)],[assessment],[(LABELS[0],score)],[SpeechTiming(300,1700,speech,1,flags)])[0][0][0]==expected

def test_invalid_timing_and_lengths():
    a=CueAssessment('A',.95,False,False)
    assert reconcile_binary([(0,2000)],[a],[(LABELS[0],.99)],[SpeechTiming(-1,1500,1000,1,())])[0]==[(UNKNOWN,0.)]
    with pytest.raises(ValueError): reconcile_binary([], [a], [])


def test_mixed_cluster_diagnostic_not_identity_split():
    from vnvoice.speaker_identity import mixed_voice_clusters
    r=[(0,2000),(3000,5000)]
    a=[CueAssessment('A',.95,False,False)]*2
    v=[(LABELS[0],.95),(LABELS[1],.95)]
    t=[SpeechTiming(x,y,1500,1,()) for x,y in r]
    assert mixed_voice_clusters(r,a,v,t)=={'A'}
    a[1]=CueAssessment('A',.95,False,True)
    assert mixed_voice_clusters(r,a,v,t)==set()
