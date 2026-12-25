import numpy as np
import pytest
from threading import Event
from vnvoice.unified_verification import VerificationDirector


def test_shared_budget_and_priority():
    d=VerificationDirector(60,True)
    items=[(i,i+4) for i in range(20)]
    selected,deferred=d.select('independent',items,lambda x:x,lambda x:x[0])
    assert selected==items[-6:] and deferred==items[:14]
    assert d.select('ctc',[(0,1)]*7,lambda x:x)==([(0,1)]*6,[(0,1)])
    assert d.report['reserved_regions']==12
    assert d.report['stages']['ctc']['deferred']==1


def test_audio_budget():
    d=VerificationDirector(60,True)
    selected,deferred=d.select('a',[(0,31),(31,62),(0,3)],lambda x:x)
    assert selected==[(0,31),(0,3)] and deferred==[(31,62)]


def test_deep_no_budget():
    d=VerificationDirector(60,False)
    items=[(0,12)]*30
    assert d.select('a',items,lambda x:x)==(items,[])


def test_exact_ctc_and_negative_cache():
    d=VerificationDirector(60,True); calls=[]
    def engine(p,t):
        calls.append(t); return (10,80) if t=='a' else None
    x=np.zeros(1600,dtype=np.float32)
    assert d.align(engine,x,'a')==(10,80)
    assert d.align(engine,x.copy(),'a')==(10,80)
    assert d.align(engine,x,'b') is None
    assert d.align(engine,x,'b') is None
    x[0]=.0001
    d.align(engine,x,'a')
    assert calls==['a','b','a'] and d.report['ctc_cache_hits']==2


def test_cancel_cache():
    e=Event();d=VerificationDirector(1,True,e);x=np.zeros(1)
    d.align(lambda *_:None,x,'a');e.set()
    with pytest.raises(InterruptedError): d.align(lambda *_:None,x,'a')
    with pytest.raises(InterruptedError): d.select('a',[],lambda x:x)


def test_deferred_recovery_preserved(tmp_path):
    import wave
    from vnvoice.recall_alignment import recover_aligned
    p=tmp_path/'a.wav'
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE',''));f.writeframes(b'\x01\x00'*16000)
    entry=dict(start=0.,end=1.,reason='independent_only_no_verified_timecode',independent_checked=True,independent='你好')
    r=dict(unresolved=[entry],recovered=0)
    assert recover_aligned([],p,r,lambda *_:pytest.fail('unexpected inference'),allowed=[])==[]
    assert r['unresolved']==[entry] and r['recovered']==0
