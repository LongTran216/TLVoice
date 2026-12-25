import numpy as np
from vnvoice.speaker_acoustic_fusion import propose
from test_rc482_acoustic_fusion import fixture

def setup():
    f=fixture()
    for i in range(6,10):
        f[0]['rows'].append(dict(row=i,start_ms=i*2000,end_ms=i*2000+1000,text=str(i),locked=False,group='known',label='A'))
    def read(a,b):
        if a in (2000,12000):return np.zeros((b-a)*16)
        return f[3](a,b)
    return f,read

def test_replacement_pcm_screen_no_extra_inference():
    f,read=setup(); out=propose(*f[:3],read,f[4]); assert out['calls']==3
    assert {x['row'] for x in out['replacement_candidates']['A']}=={7,8,9}
    assert out['signal_quality'][6]['reason']=='low_ac_energy'
    assert out['results'][0]['identity'] is None

def test_no_replacement_for_healthy_profiles():
    f,_=setup(); out=propose(*f);assert out['replacement_candidates']=={} and out['replacement_pcm_checks']==0

def test_reuse_existing_pcm_quality():
    f,read=setup(); seen=[]
    # Two valid A anchors remain after one silent sample; row 7 is a target.
    f[2].append(dict(f[0]['rows'][7],identity='A'))
    def counting(a,b):seen.append(a);return read(a,b)
    out=propose(*f[:3],counting,lambda x:[0,1] if .05<x[0]<.09 else [1,0],selected_rows=[7]);
    assert out['results'][1]['identity']=='A'
    assert any(x['row']==7 for x in out['replacement_candidates']['A'])
    assert seen.count(14000)==1

def test_limit_and_exclude_anchors():
    f,read=setup(); f[0]['rows'][0]['label']='A'; f[0]['rows'][0]['group']='known'
    for i in range(10,100): f[0]['rows'].append(dict(row=i,start_ms=i*2000,end_ms=i*2000+1000,text=str(i),locked=False,group='known',label='A'))
    out=propose(*f[:3],read,f[4]);assert out['replacement_pcm_checks']==12
    assert len(out['replacement_candidates']['A'])==4
    assert all(x['row']>5 for x in out['replacement_candidates']['A'])
