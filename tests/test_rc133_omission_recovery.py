from test_rc121_coverage import pcm
from vnvoice.omission_recovery import recover_omissions
from vnvoice.video_tools import Cue
import pytest
import threading


def report():
    return {'possible_omissions':[dict(start=.2,end=1.2,original='你走',candidate='你快走',reason='contextual_insertion_agreement')]}


def test_recover(pcm):
    r=report(); c=Cue(200,1200,'你走',speaker='A')
    assert recover_omissions([c],pcm,r,lambda *_:(100,800))==[Cue(200,1200,'你快走',speaker='A')]
    assert r['omission_recovered']==1 and not r['possible_omissions']

@pytest.mark.parametrize('bounds',[None,(-1,900),(100,1001),(100,120),(float('nan'),800)])
def test_reject(pcm,bounds):
    r=report(); c=Cue(200,1200,'你走')
    assert recover_omissions([c],pcm,r,lambda *_:bounds)==[c]
    assert r['possible_omissions'] and r['omission_recovered']==0


def test_conflict(pcm):
    r=report(); r['possible_omissions']*=2
    c=Cue(200,1200,'你走')
    assert recover_omissions([c],pcm,r,lambda *_:pytest.fail('unexpected inference'))==[c]


def test_changed_cue(pcm):
    r=report(); c=Cue(200,1200,'你别走')
    assert recover_omissions([c],pcm,r,lambda *_:pytest.fail('unexpected inference'))==[c]


def test_cache(pcm,tmp_path):
    c=Cue(200,1200,'你走'); r=report()
    recover_omissions([c],pcm,r,lambda *_:(100,800),checkpoint=tmp_path)
    r=report(); recover_omissions([c],pcm,r,lambda *_:pytest.fail('cache miss'),checkpoint=tmp_path)
    assert r['ctc_cache_hits']==1 and r['omission_recovered']==1


def test_cancel(pcm):
    r=report(); event=threading.Event(); event.set()
    with pytest.raises(InterruptedError): recover_omissions([],pcm,r,lambda *_:None,cancel=event)
    assert len(r['possible_omissions'])==1

@pytest.mark.parametrize('cues',[ [Cue(200,1200,'你走',karaoke=True)], [Cue(200,1200,'你走'),Cue(900,1500,'原文')], [Cue(200,1200,'你走'),Cue(200,1200,'你走')] ])
def test_protected(pcm,cues):
    r=report()
    assert recover_omissions(cues,pcm,r,lambda *_:pytest.fail('unexpected inference'))==cues
    assert r['possible_omissions']

def test_no_substitution(pcm):
    r=report();r['possible_omissions'][0]['candidate']='我快走'
    c=Cue(200,1200,'你走')
    assert recover_omissions([c],pcm,r,lambda *_:pytest.fail('unexpected inference'))==[c]
