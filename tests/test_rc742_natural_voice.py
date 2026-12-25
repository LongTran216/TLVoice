import numpy as np
import soundfile as sf
import pytest
from vnvoice.subtitle_dubbing import compress_digital_pauses


def legacy(x, budget, rate, keep_ms):
    nz = np.flatnonzero(x)
    if len(nz)<2: return x
    keep=round(rate*keep_ms/1000)
    cuts=[]
    for j in sorted(np.flatnonzero(np.diff(nz)>keep+1), key=lambda j:int(nz[j+1]-nz[j]), reverse=True):
        a,b=int(nz[j])+1,int(nz[j+1])
        if b-a<round(rate*.35) or b-a<=keep: continue
        remove=min(budget,b-a-keep)
        if remove<=0: break
        start=a+(b-a-remove)//2
        cuts.append((start,start+remove)); budget-=remove
        if budget<=0: break
    mask=np.ones(len(x),dtype=bool)
    for a,b in cuts: mask[a:b]=False
    return x[mask]

@pytest.mark.parametrize('seed',range(20))
def test_pcm_equivalence(tmp_path,seed):
    rng=np.random.default_rng(seed)
    rate=24000
    parts=[rng.integers(-32768,32768,int(rng.integers(1,24000)),dtype=np.int16) if i%2 else np.zeros(int(rng.integers(0,24000)),dtype=np.int16) for i in range(9)]
    x=np.concatenate(parts)
    if seed%2: x=x[10000:]
    budget=int(rng.integers(1,48000)); keep=int(rng.integers(40,600))
    expected=legacy(x,budget,rate,keep)
    a,b=tmp_path/'a.wav',tmp_path/'b.wav'; sf.write(a,x,rate)
    assert compress_digital_pauses(a,b,budget,rate,keep)==len(expected)
    actual=sf.read(b,dtype='int16')[0] if b.exists() else x
    np.testing.assert_array_equal(actual,expected)

@pytest.mark.parametrize('x',[np.zeros(24000,dtype=np.int16),np.ones(24000,dtype=np.int16),np.r_[np.zeros(12000),np.ones(12000)].astype('int16'),np.r_[np.ones(12000),np.zeros(12000)].astype('int16')])
def test_no_internal_pause(tmp_path,x):
    a,b=tmp_path/'a.wav',tmp_path/'b.wav'; sf.write(a,x,24000)
    assert compress_digital_pauses(a,b,24000)==len(x)
    assert not b.exists()

def test_equal_pauses_earliest_first(tmp_path):
    x=np.r_[np.ones(100),np.zeros(12000),np.ones(100)*2,np.zeros(12000),np.ones(100)*3].astype('int16')
    a,b=tmp_path/'a.wav',tmp_path/'b.wav'; sf.write(a,x,24000)
    assert compress_digital_pauses(a,b,1000)==len(x)-1000
    np.testing.assert_array_equal(sf.read(b,dtype='int16')[0],legacy(x,1000,24000,180))
