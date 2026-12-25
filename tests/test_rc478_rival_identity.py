import numpy as np
import pytest
from vnvoice.speaker_identity_verify import verify_context
from vnvoice.speaker_identity import binary_context_decisions
from vnvoice.speaker_quality import CueAssessment
from vnvoice.speech_timing import SpeechTiming
from vnvoice.voice_classifier import LABELS, UNKNOWN


def fixture(rival=True):
    r=[(0,1500),(2000,3500),(4000,4700),(5000,6500)]
    a=[CueAssessment('A',.96,False,False)]*4
    v=[(LABELS[0],x) for x in [.97,.96,.81,.98]]
    if rival:
        r.append((7000,8500));a.append(CueAssessment('B',.96,False,False));v.append((UNKNOWN,0.))
    t=[SpeechTiming(x,y,y-x,1,()) for x,y in r]
    pcm=np.zeros(r[-1][1]*16,dtype=np.int16)
    for i,(x,y) in enumerate(r):pcm[x*16:y*16]=1000*(i+1)
    return r,a,v,t,pcm


def test_unknown_gender_rival_can_veto():
    r,a,v,t,pcm=fixture()
    verdict=verify_context(r,a,v,t,pcm,lambda x:[1,0])
    assert verdict=={2:'identity_rival'}
    d,_=binary_context_decisions(r,a,v,t,identity_verdicts=verdict)
    assert d[2][0][0]==UNKNOWN and d[0][0]==v[0]


def test_distinct_unknown_gender_rival_allows_verification():
    args=fixture()
    assert verify_context(*args,lambda x:[0,1] if x.mean()*32768>4900 else [1,0])=={2:'identity_verified'}


def test_rival_budget_cannot_silently_accept():
    assert verify_context(*fixture(),lambda x:[1,0],budget=4)=={2:'identity_missing_rival'}


def test_inference_error_is_local_and_conservative():
    def infer(x):
        if x.mean()*32768>4900:raise RuntimeError('bad sample')
        return [1,0]
    assert verify_context(*fixture(),infer)=={2:'identity_missing_rival'}


def test_interrupt_propagates():
    def infer(x):raise InterruptedError()
    with pytest.raises(InterruptedError):verify_context(*fixture(),infer)
