import numpy as np
from vnvoice.speaker_refinement import refine, conflicting_pairs
from vnvoice.speaker_identity import reconcile_groups
from vnvoice.speaker_quality import CueAssessment
from vnvoice.speech_timing import SpeechTiming
from vnvoice.voice_classifier import LABELS, UNKNOWN


def test_secondary_only_for_primary_candidates():
    turns=[[i*2200,i*2200+2000,label,None] for i,label in enumerate('ABCABC')]
    audio=np.linspace(.08,.18,220000,dtype=np.float32)
    vectors=iter([[1,0],[1,0],[1,0],[1,0],[0,1],[0,1]])
    calls=[]
    result,n=refine(turns,audio,16000,lambda _:next(vectors),lambda x:(calls.append(len(x)) or [1,0]))
    assert n==1 and len(calls)==4
    assert [r[:2] for r in result]==[r[:2] for r in turns]


def test_no_secondary_when_primary_rejects():
    turns=[[i*2200,i*2200+2000,label,None] for i,label in enumerate('ABAB')]
    vectors=iter([[1,0],[1,0],[0,1],[0,1]])
    def forbidden(_): raise AssertionError('secondary not required')
    assert refine(turns,np.linspace(.08,.18,160000,dtype=np.float32),16000,lambda _:next(vectors),forbidden)[1]==0


def test_secondary_veto_preserved():
    turns=[[i*2200,i*2200+2000,label,None] for i,label in enumerate('ABAB')]
    vectors=iter([[1,0],[1,0],[0,1],[0,1]])
    assert refine(turns,np.linspace(.08,.18,160000,dtype=np.float32),16000,lambda _:[1,0],lambda _:next(vectors))[1]==0


def test_overlap_sweep_nested_and_touching():
    assert conflicting_pairs([[0,100,'A'],[10,20,'B'],[20,30,'C'],[100,110,'D']])=={frozenset('AB'),frozenset('AC')}


def test_profile_requires_actual_speech_duration():
    regions=[(i*2000,i*2000+1500) for i in range(4)]
    assessments=[CueAssessment('A',.95,False,False)]*4
    votes=[(LABELS[0],.95)]*3+[(UNKNOWN,.6)]
    timing=[SpeechTiming(a,b,800,1,()) for a,b in regions]
    result,profiles=reconcile_groups(regions,assessments,votes,timing)
    assert not profiles and result[-1][0]==UNKNOWN


def test_stale_vad_cannot_label_cue():
    result,_=reconcile_groups([(1000,2000)],[CueAssessment('A',.95,False,False)],[(LABELS[0],.99)],[SpeechTiming(0,1000,900,1,())])
    assert result==[(UNKNOWN,0.)]
