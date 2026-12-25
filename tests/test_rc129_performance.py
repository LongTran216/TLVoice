import threading
import pytest
from vnvoice.recognition_performance import EvidenceCache
from vnvoice.recall_alignment import recover_aligned
from test_rc125_recall_alignment import report
from test_rc121_coverage import pcm, Model
from vnvoice.coverage_asr import audit_coverage
from vnvoice.recall_verifier import confirm_pending
from test_rc123_recall_verifier import Verifier

@pytest.mark.parametrize('kind,value',[('independent',''),('independent','快走'),('ctc',None),('ctc',(100,300))])
def test_cache(kind,value,tmp_path):
    r={}; c=EvidenceCache(tmp_path,kind,r)
    assert c.run([1,2],lambda:value)==value
    assert c.run([1,2],lambda:pytest.fail('unexpected inference'))==value
    assert r[kind+'_calls']==1 and r[kind+'_memory_hits']==1
    disk_report={}
    assert EvidenceCache(tmp_path,kind,disk_report).run([1,2],lambda:pytest.fail('unexpected disk inference'))==value
    assert disk_report[kind+'_cache_hits']==1
    assert r[kind+'_inference_seconds']>=0

def test_corrupt(tmp_path):
    c=EvidenceCache(tmp_path,'independent',{})
    c.run([1],lambda:'a'); next(tmp_path.glob('*.json')).write_text('{}')
    assert c.run([1],lambda:'b')=='b'
    assert c.run([2],lambda:'c')=='c'

def test_cancel(tmp_path):
    c=EvidenceCache(tmp_path,'ctc',{}); event=threading.Event()
    def compute(): event.set(); return (100,300)
    with pytest.raises(InterruptedError): c.run([1],compute,event)
    assert not list(tmp_path.glob('*.json'))

def test_ctc_resume(pcm,tmp_path):
    r=report(); a=recover_aligned([],pcm,r,lambda *_:(300,700),checkpoint=tmp_path)
    r=report(); b=recover_aligned([],pcm,r,lambda *_:pytest.fail('unexpected inference'),checkpoint=tmp_path)
    assert a==b and r['ctc_cache_hits']==1

def test_independent_resume(pcm,tmp_path):
    def run(verifier):
        pending=[]; out,r=audit_coverage(Model(['','','']),pcm,pcm,[],'zh',3,{'beam_size':6},bandpass=pcm,pending=pending)
        r.update(independent_checked=0,independent_recovered=0)
        confirm_pending(out,pending,pcm,verifier,r,checkpoint=tmp_path)
        return r
    a=run(Verifier('快走')); b=run(None)
    assert a['unresolved']==b['unresolved'] and b['independent_cache_hits']==1

def test_whisper_timing(pcm):
    _,r=audit_coverage(Model(['好','好']),pcm,pcm,[],'zh',3,{'beam_size':6})
    assert r['decode_calls']==2 and r['whisper_inference_seconds']>=0

def test_lazy_engine(pcm,tmp_path):
    from vnvoice.recognition_performance import LazyEngine
    calls=[]
    def factory():
        calls.append(1)
        return lambda *_:(300,700)
    for _ in range(2):
        r=report(); engine=LazyEngine(factory)
        assert recover_aligned([],pcm,r,engine,checkpoint=tmp_path)
    assert calls==[1] and engine.instance is None
