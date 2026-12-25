import numpy as np
import pytest
from vnvoice.speaker_identity_verify import verify_context
from vnvoice.speaker_quality import CueAssessment
from vnvoice.speech_timing import SpeechTiming
from vnvoice.voice_classifier import LABELS, UNKNOWN
from test_rc250_identity_verification import fixture

@pytest.mark.parametrize('rival_vector,expected', [([1,0],'identity_rival'),([0,1],'identity_verified')])
def test_long_preceding_rival_is_not_hidden_by_start_time(rival_vector,expected):
    r,a,v,t,pcm=fixture()
    offset=40000
    r=[(0,39000)]+[(x+offset,y+offset) for x,y in r]
    a=[CueAssessment('B',.96,False,False)]+a
    v=[(UNKNOWN,0.)]+v
    t=[SpeechTiming(x,y,y-x,1,()) for x,y in r]
    pcm=np.concatenate([np.full(39000*16,5000,dtype=np.int16),np.zeros(1000*16,dtype=np.int16),pcm])
    def infer(x):return rival_vector if x.mean()*32768>4900 else [1,0]
    assert verify_context(r,a,v,t,pcm,infer)=={3:expected}

def test_long_rival_missing_budget_is_not_verified():
    r,a,v,t,pcm=fixture()
    r=[(0,39000)]+[(x+40000,y+40000) for x,y in r]
    a=[CueAssessment('B',.96,False,False)]+a
    v=[(UNKNOWN,0.)]+v
    t=[SpeechTiming(x,y,y-x,1,()) for x,y in r]
    pcm=np.concatenate([np.full(39000*16,5000,dtype=np.int16),np.zeros(1000*16,dtype=np.int16),pcm])
    assert verify_context(r,a,v,t,pcm,lambda x:[1,0],budget=4)=={3:'identity_missing_rival'}
