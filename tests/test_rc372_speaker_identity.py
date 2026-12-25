import numpy as np
from vnvoice.speaker_identity_verify import verify_context
from vnvoice.speaker_identity import binary_context_decisions
from vnvoice.speaker_quality import CueAssessment
from vnvoice.speech_timing import SpeechTiming
from vnvoice.voice_classifier import LABELS, UNKNOWN


def inputs(rivals=False):
    regions=[(0,1500),(2000,3500),(4000,4700),(5000,6500)]
    scores=[.97,.96,.81,.98]
    speakers=['A']*4
    if rivals:
        regions.extend([(7000,8500),(9000,10500)])
        scores.extend([.98,.98]); speakers.extend(['B','B'])
    assessments=[CueAssessment(s,.96,False,False) for s in speakers]
    votes=[(LABELS[0 if s=='A' else 1],p) for s,p in zip(speakers,scores)]
    timing=[SpeechTiming(a,b,b-a,1,()) for a,b in regions]
    pcm=np.zeros(regions[-1][1]*16,dtype=np.int16)
    for i,(a,b) in enumerate(regions): pcm[a*16:b*16]=1000*(i+1)
    return regions,assessments,votes,timing,pcm


def test_target_quality_before_anchor_inference():
    r,a,v,t,pcm=inputs(); pcm[4000*16:4700*16]=0; calls=[]
    assert verify_context(r,a,v,t,pcm,lambda x: calls.append(x) or [1,0])=={2:'identity_missing_target'}
    assert not calls


def test_duplicate_anchor_pcm_skips_impossible_inference():
    r,a,v,t,pcm=inputs(); pcm[2000*16:3500*16]=pcm[:1500*16]; calls=[]
    assert verify_context(r,a,v,t,pcm,lambda x: calls.append(x) or [1,0])=={2:'identity_missing_anchors'}
    assert len(calls)==0


def test_second_rival_sample_vetoes_contextual_inheritance():
    r,a,v,t,pcm=inputs(True)
    def infer(x): return [0,1] if 4900<float(x.mean())*32768<5100 else [1,0]
    result=verify_context(r,a,v,t,pcm,infer)
    assert result=={2:'identity_rival'}
    decisions,_=binary_context_decisions(r,a,v,t,identity_verdicts=result)
    assert decisions[2][0][0]==UNKNOWN and decisions[0][0]==v[0]


def test_rival_budget_abstains_instead_of_accepting():
    r,a,v,t,pcm=inputs(True); calls=[]
    def infer(x):
        calls.append(x)
        return [0,1] if float(x.mean())*32768>4900 else [1,0]
    assert verify_context(r,a,v,t,pcm,infer,budget=5)=={2:'identity_missing_rival'}
    assert len(calls)==5
    assert verify_context(r,a,v,t,pcm,infer,budget=6)=={2:'identity_verified'}


def test_duplicate_rival_does_not_spend_second_inference():
    r,a,v,t,pcm=inputs(True); pcm[9000*16:10500*16]=pcm[7000*16:8500*16]; calls=[]
    def infer(x):
        calls.append(x)
        return [0,1] if float(x.mean())*32768>4900 else [1,0]
    assert verify_context(r,a,v,t,pcm,infer,budget=5)=={2:'identity_verified'}
    assert len(calls)==5
