import numpy as np
import pytest
from threading import Event
from vnvoice.speaker_acoustic_fusion import propose
from test_rc482_acoustic_fusion import fixture

@pytest.mark.parametrize('failure',['exception','nan','zero'])
def test_duplicate_failed_pcm_consumes_one_call(failure):
    f=fixture(); calls=[]
    def extract(x):
        calls.append(1)
        if failure=='exception':raise RuntimeError('bad')
        return [np.nan,0] if failure=='nan' else [0,0]
    r=propose(*f[:3],lambda a,b:f[3](2000,3000),extract)
    assert r['calls']==len(calls)==1
    assert r['results'][0]['identity'] is None

def test_incompatible_reference_dimensions_are_conflict():
    f=fixture()
    r=propose(*f[:4],lambda x:[1,0] if x[0]<.05 else [0,1,0])
    assert r['cross_profile_conflicts']==[['A','B']]
    assert not r['reference_banks_complete']
    assert r['results'][0]['identity'] is None
    assert r['calls']==4

def test_cancel_during_last_inference():
    f=fixture(); event=Event()
    def extract(x):
        if x[0]>.09:event.set()
        return f[4](x)
    with pytest.raises(InterruptedError):propose(*f[:4],extract,cancel=event)

def test_cancel_during_invalid_last_inference():
    f=fixture(); event=Event()
    def extract(x):
        if x[0]>.09:
            event.set();return [np.nan,0]
        return f[4](x)
    with pytest.raises(InterruptedError):propose(*f[:4],extract,cancel=event)

def test_replacement_rechecks_overlap(monkeypatch):
    f=fixture(); f[0]['rows'].append(dict(row=6,start_ms=10500,end_ms=11000,text='overlap',locked=False,group='known',label='A'))
    from vnvoice import speaker_profile_quality
    monkeypatch.setattr(speaker_profile_quality,'suggested_samples',lambda *a,**k:{'A':[6]})
    r=propose(*f[:4],lambda x:[1,0])
    assert r['replacement_pcm_checks']==0
    assert not r['replacement_candidates']
