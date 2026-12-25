import numpy as np
import pytest
from vnvoice import voice_sample_quality as q


def original(x, spans, rate):
    candidates=[]; seen=set()
    for lo,hi in spans:
        if not 0<=lo<hi<=len(x): continue
        for size in (round(.8*rate), round(1.2*rate), round(2*rate)):
            if hi-lo<size: continue
            starts=list(range(lo,hi-size+1,max(1,round(.4*rate))))
            if starts[-1]!=hi-size: starts.append(hi-size)
            for start in starts:
                key=start,start+size
                if key in seen: continue
                seen.add(key)
                score=q.sample_quality(x[start:start+size],rate)
                if score is not None: candidates.append((*key,score))
    return [x[a:b] for a,b in q._best_pair(candidates)]

@pytest.mark.parametrize('rate',[16000,22050,11025])
@pytest.mark.parametrize('kind',['normal','quiet','clipped','invalid','float64'])
def test_parity(rate,kind):
    rng=np.random.default_rng(352)
    x=rng.uniform(-.1,.1,rate*4+17).astype(np.float32)
    x[:rate//3]=0
    if kind=='quiet': x*=.01
    if kind=='clipped': x[rate:rate+rate//40]=1.
    if kind=='invalid': x[rate]=np.nan
    if kind=='float64': x=x.astype(np.float64)
    spans=[(0,len(x)),(17,rate*3),(0,len(x)),(-1,20)]
    a=original(x,spans,rate); b=q.select_context_samples(x,spans,rate)
    assert len(a)==len(b)
    assert all(np.array_equal(i,j,equal_nan=True) for i,j in zip(a,b))


def test_aligned_uses_shared_frames(monkeypatch):
    x=np.random.default_rng(352).uniform(-.1,.1,64000).astype(np.float32)
    expected=original(x,[(0,len(x))],16000)
    monkeypatch.setattr(q,'sample_quality',lambda *a:pytest.fail('aligned window recalculated'))
    actual=q.select_context_samples(x,[(0,len(x))],16000)
    assert all(np.array_equal(a,b) for a,b in zip(expected,actual))
    assert len(actual)==2
