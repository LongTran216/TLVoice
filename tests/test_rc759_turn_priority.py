import numpy as np
import pytest
from dataclasses import replace
from threading import Event
from test_rc251_turn_context import inputs
from vnvoice.speaker_turn_context import recover_turn_votes
from vnvoice.speaker_diarization import SpeakerTurn
from vnvoice.speech_timing import SpeechTiming
from vnvoice.voice_classifier import LABELS


def test_budget_prefers_shared_block():
    r,a,v,t,pcm,turns=inputs()
    r=[(1000,1500),(5000,5500),(5500,6000),(6000,6500)]
    a=[a[0]]*4; v=[(LABELS[0],.90)]*4
    t=[SpeechTiming(x,y,y-x,1,()) for x,y in r]
    pcm=np.full(128000,1000,dtype=np.int16)
    turns=[SpeakerTurn(0,4000,'A'),SpeakerTurn(4000,8000,'A')]
    calls=[]
    def predict(x):
        calls.append(len(x)); return [.97,.03]
    out=recover_turn_votes(r,a,v,t,pcm,turns,predict,lambda x:[(0,len(x))],budget=2)
    assert set(out)=={1,2,3}
    assert len(calls)==2
    out=recover_turn_votes(r,a,v,t,pcm,turns,predict,lambda x:[(0,len(x))],budget=2,excluded={1,2,3})
    assert set(out)=={0}

@pytest.mark.parametrize('score',[1.01,float('inf'),float('nan')])
def test_invalid_turn_support(score):
    r,a,v,t,pcm,turns=inputs()
    turns=[replace(turns[0],support_score=score)]
    assert not recover_turn_votes(r,a,v,t,pcm,turns,lambda x:[.97,.03],lambda x:[(0,len(x))])


def test_cancel_on_final_prediction():
    r,a,v,t,pcm,turns=inputs(); cancel=Event(); calls=[]
    def predict(x):
        calls.append(1)
        if len(calls)==2: cancel.set()
        return [.97,.03]
    with pytest.raises(InterruptedError):
        recover_turn_votes(r,a,v,t,pcm,turns,predict,lambda x:[(0,len(x))],cancel=cancel)
