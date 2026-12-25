import numpy as np
import pytest
from vnvoice.speaker_acoustic_fusion import propose

def fixture():
    rows=[dict(row=i,start_ms=i*2000,end_ms=i*2000+1000,text=str(i),locked=False,group='unknown') for i in range(1,6)]
    anchors=[dict(rows[i-1],identity='A' if i<3 else 'B') for i in range(1,5)]
    review=dict(reviewed_source=[rows[4]],suggestions=[rows[4]])
    def read(a,b):return (a/100000 + .02*np.sin(np.arange((b-a)*16)*.1)).astype(np.float32)
    def extract(x):return [1,0] if x[0]<.05 or x[0]>.09 else [0,1]
    return dict(rows=rows),review,anchors,read,extract

def test_match():
    r=propose(*fixture());assert r['results'][0]['identity']=='A' and r['calls']==5

def test_budget():
    r=propose(*fixture(),budget=4);assert r['results'][0]['identity'] is None and r['calls']==4

def test_rival():
    f=fixture();r=propose(*f[:4],lambda x:[1,0]);assert r['results'][0]['status']=='ambiguous'

def test_locked():
    f=fixture();f[0]['rows'][4]['locked']=True;assert propose(*f)['calls']==0

def test_stale():
    f=fixture();f[1]['suggestions']=[dict(f[1]['suggestions'][0],text='stale')]
    with pytest.raises(ValueError):propose(*f)

def test_gender():
    f=fixture();f[2][0]['identity']='Nam'
    with pytest.raises(ValueError):propose(*f)

def test_duplicate_pcm():
    f=fixture();r=propose(*f[:3],lambda a,b:np.ones((b-a)*16,dtype=np.float32)*.1,f[4]);assert r['results'][0]['identity'] is None

def test_overlap():
    f=fixture();f[0]['rows'].append(dict(row=6,start_ms=10500,end_ms=11000,text='overlap',locked=False,group='unknown'))
    assert propose(*f)['results'][0]['status']=='missing_target'

def test_cancel():
    import threading
    e=threading.Event();e.set()
    with pytest.raises(InterruptedError):propose(*fixture(),cancel=e)
