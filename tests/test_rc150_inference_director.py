import pytest
import numpy as np
from threading import Event
from vnvoice.inference_director import InferenceDirector, BudgetExhausted
from vnvoice.unified_verification import VerificationDirector
from vnvoice.recognition_performance import EvidenceCache


def test_shared_actual_calls_and_time():
    ticks=[0.]
    d=InferenceDirector(180,clock=lambda:ticks[0])
    for _ in range(12):
        with d.attempt('whisper_recovery',2): ticks[0]+=5
    with d.attempt('sherpa',2): ticks[0]+=60
    with pytest.raises(BudgetExhausted):
        with d.attempt('ctc',1): pytest.fail('budget bypass')
    assert d.report['calls']==13 and d.report['elapsed_seconds']==120
    assert d.report['denied']==1


def test_audio_limit_and_actual_call_limit():
    d=InferenceDirector(180)
    with d.attempt('whisper_recovery',72): pass
    with pytest.raises(BudgetExhausted):
        with d.attempt('sherpa',.1): pass
    d=InferenceDirector(180)
    for i in range(18):
        with d.attempt('ctc',.1): pass
    with pytest.raises(BudgetExhausted):
        with d.attempt('whisper_recovery',.1): pass
    assert d.report['calls']==18


def test_cache_hit_free_and_denial_not_cached(tmp_path):
    d=InferenceDirector(60); v=VerificationDirector(60,True,inference=d)
    pcm=np.zeros(16000); calls=[]
    def engine(p,t): calls.append(t); return (0,100)
    assert v.align(engine,pcm,'a')==(0,100)
    for i in range(5):
        with d.attempt('whisper_recovery',1): pass
    assert v.align(engine,pcm,'a')==(0,100)
    r={}; c=EvidenceCache(tmp_path,'ctc',r)
    with pytest.raises(BudgetExhausted): c.run('b',lambda:v.align(engine,pcm,'b'))
    assert not list(tmp_path.glob('*.json')) and r['ctc_calls']==0
    assert v.align(engine,pcm,'b',explicit=True)==(0,100)
    assert calls==['a','b']


def test_deep_and_cancel():
    event=Event(); d=InferenceDirector(1,False,event)
    for _ in range(20):
        with d.attempt('ctc',10): pass
    event.set()
    with pytest.raises(InterruptedError):
        with d.attempt('ctc',1): pass


def test_shared_whisper_and_sherpa(tmp_path):
    from test_rc149_pipeline_recovery import make_pcm, run
    from test_rc121_coverage import Model
    from vnvoice.recall_verifier import confirm_pending
    d=InferenceDirector(10); p=make_pcm(tmp_path); pending=[]
    m=Model(['']); rows,r=run(m,p,[],[(16000,32000)],inference=d,pending=pending)
    assert d.report['calls']==1 and pending
    for _ in range(5):
        with d.attempt('ctc',.1): pass
    class Forbidden:
        def create_stream(self): pytest.fail('engine loaded despite budget')
    assert confirm_pending(rows,pending,p,Forbidden(),r,inference=d,checkpoint=tmp_path/'cache')==[]
    assert r['independent_inference_deferred']==1 and r['unresolved']
