from dataclasses import replace
from threading import Event
import pytest
from test_rc478_rival_identity import fixture
from vnvoice.speaker_identity_verify import verify_context

@pytest.mark.parametrize('flag',['leading_gap','trailing_gap'])
def test_rival_with_safe_pause_still_competes(flag):
    r,a,v,t,pcm=fixture()
    t[-1]=replace(t[-1],flags=(flag,),start_ms=7300 if flag=='leading_gap' else 7000,end_ms=8200 if flag=='trailing_gap' else 8500,speech_ms=1200)
    assert verify_context(r,a,v,t,pcm,lambda x:[1,0])=={2:'identity_rival'}
    assert verify_context(r,a,v,t,pcm,lambda x:[0,1] if x.mean()*32768>4900 else [1,0])=={2:'identity_verified'}

@pytest.mark.parametrize('score',[float('inf'),1.5])
def test_invalid_near_anchor_not_used(score):
    r,a,v,t,pcm=fixture(False)
    # Add a valid distant anchor so contextual decision still has three valid votes.
    import numpy as np
    r.append((7000,8500));a.append(a[0]);v.append(v[0]);t.append(replace(t[0],start_ms=7000,end_ms=8500))
    pcm=np.pad(pcm,(0,32000));pcm[7000*16:8500*16]=5000
    a[1]=replace(a[1],score=score)
    calls=[]
    def infer(x):
        calls.append(round(float(x.mean())*32768));return [1,0]
    assert verify_context(r,a,v,t,pcm,infer)=={2:'identity_verified'}
    assert 2000 not in calls

@pytest.mark.parametrize('failure',[False,True])
def test_cancel_during_final_rival(failure):
    args=fixture(); event=Event()
    def infer(x):
        if x.mean()*32768>4900:
            event.set()
            if failure: raise RuntimeError('cancelled backend')
        return [1,0]
    with pytest.raises(InterruptedError): verify_context(*args,infer,cancel=event)
