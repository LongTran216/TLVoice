from test_rc121_coverage import pcm
from vnvoice.recall_alignment import recover_aligned
from vnvoice.video_tools import Cue
import pytest
import threading

def report():
    return {'recovered':0,'unresolved':[{'start':0.,'end':3.,'independent':'快走','independent_checked':True,'reason':'independent_only_no_verified_timecode'}]}

def test_recover(pcm):
    r=report(); old=Cue(2000,2500,'原文')
    out=recover_aligned([old],pcm,r,lambda *_:(300,700))
    assert out==[Cue(300,700,'快走'),old] and r['ctc_recovered']==1 and not r['unresolved']

@pytest.mark.parametrize('bounds',[None,(-5,700),(100,3100),(100,120),(float('nan'),700),(2100,2300)])
def test_reject(pcm,bounds):
    r=report(); old=Cue(2000,2500,'原文')
    assert recover_aligned([old],pcm,r,lambda *_:bounds)==[old]
    assert r['ctc_recovered']==0 and r['unresolved']

def test_cancel(pcm):
    r=report(); cancel=threading.Event();cancel.set()
    with pytest.raises(InterruptedError): recover_aligned([],pcm,r,lambda *_:(100,300),cancel=cancel)
    assert r['recovered']==0
