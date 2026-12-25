import threading
import pytest
from vnvoice.recognition_performance import EvidenceCache
from vnvoice.recall_verifier import confirm_pending
from test_rc123_recall_verifier import Verifier
from test_rc121_coverage import pcm, row

@pytest.mark.parametrize('value',[None,(100,200)])
def test_local_cache_without_checkpoint(value):
    report={}; cache=EvidenceCache(None,'ctc',report)
    assert cache.run([1,2,'a'],lambda:value)==value
    assert cache.run([1,2,'a'],lambda:pytest.fail('duplicate inference'))==value
    assert report['ctc_calls']==1 and report['ctc_memory_hits']==1
    assert cache.run([1,2,'b'],lambda:(200,300))==(200,300)

def test_bounded_cache():
    cache=EvidenceCache(None,'independent',{})
    for i in range(40): cache.run([i],lambda:str(i))
    assert len(cache._memory)==32
    assert cache.run([0],lambda:'new')=='new'

def test_cancel_even_on_memory_hit():
    cache=EvidenceCache(None,'independent',{})
    cache.run([1],lambda:'hello')
    event=threading.Event(); event.set()
    with pytest.raises(InterruptedError): cache.run([1],lambda:'other',event)

def test_reject_overlapping_new_rows(pcm):
    r=dict(independent_checked=0,independent_recovered=0,recovered=0,unresolved=[])
    assert confirm_pending([],[(0,1,[[row(.1,.5,'甲'),row(.4,.8,'乙')]])],pcm,Verifier('甲乙'),r)==[]

def test_truncated_pcm(pcm):
    with open(pcm,'r+b') as f: f.truncate(50)
    r=dict(independent_checked=0,independent_recovered=0,recovered=0,unresolved=[])
    with pytest.raises(ValueError,match='PCM'):
        confirm_pending([],[(0,1,[])],pcm,Verifier('甲'),r)
