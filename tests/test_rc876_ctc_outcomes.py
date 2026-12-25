import wave
import pytest
from vnvoice.ctc_alignment import refine_ctc, summarize_outcomes
from vnvoice.video_tools import Cue
from vnvoice.inference_director import BudgetExhausted

@pytest.fixture
def wav(tmp_path):
    p=tmp_path/'source.wav'
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes(bytes(64000))
    return p

@pytest.mark.parametrize('bounds,status', [((500,1000),'confirmed'),((600,1100),'changed'),(None,'no_path'),((float('nan'),1000),'invalid_bounds'),((True,1000),'invalid_bounds'),((-1,1000),'invalid_bounds'),((500,), 'invalid_bounds')])
def test_outcome(wav,bounds,status):
    c=Cue(500,1000,'你好'); r={}
    out=refine_ctc([c],wav,lambda *_:bounds,report=r)
    assert summarize_outcomes(r,out)['counts']=={status:1}
    if status!='changed': assert out==[c]

def test_budget(wav):
    def fail(*_): raise BudgetExhausted('budget')
    r={}; c=Cue(500,1000,'你好')
    assert refine_ctc([c],wav,fail,report=r)==[c]
    assert summarize_outcomes(r,[c])['counts']=={'budget_deferred':1}

def test_reverted(wav):
    r={}; c=Cue(500,1000,'你好')
    refine_ctc([c],wav,lambda *_:(600,1100),report=r)
    assert summarize_outcomes(r,[c])['counts']=={'reverted':1}
    r['completed']=False
    assert summarize_outcomes(r,[c])['counts']=={'stage_incomplete':1}

def test_ineligible(wav):
    r={}; c=Cue(500,3000,'你好')
    assert refine_ctc([c],wav,lambda *_:pytest.fail('unexpected'),report=r)==[c]
    assert summarize_outcomes(r,[c])['counts']=={'ineligible_window':1}
