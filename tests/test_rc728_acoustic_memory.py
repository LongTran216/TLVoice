import numpy as np
import pytest
from vnvoice import background_intelligence as b

@pytest.fixture(autouse=True)
def reset():
    b.clear_profile_cache()
    yield
    b.clear_profile_cache()

def test_shared_content_and_mutation(monkeypatch):
    calls=[]
    original=b._compute_profile
    def spy(x):
        calls.append(1)
        return original(x)
    monkeypatch.setattr(b,'_compute_profile',spy)
    x=np.sin(np.arange(16000)*.1).astype('f')
    expected=b.profile(x)
    assert b.profile(x.copy())==expected
    assert len(calls)==1
    x[:]=0
    assert b.profile(x)['kind']=='unknown'
    assert len(calls)==2

def test_result_isolation():
    x=np.ones(640,dtype='f')
    result=b.profile(x)
    result['kind']='bad'
    assert b.profile(x)['kind']!='bad'

def test_lru_and_clear(monkeypatch):
    monkeypatch.setattr(b,'_CACHE_MAX_ENTRIES',2)
    for i in [1,2,1,3]: b.profile(np.full(640,i,dtype='f'))
    assert len(b._cache)==2
    before=list(b._cache)
    b.profile(np.ones(640,dtype='f'))
    assert list(b._cache)==before[::-1]
    b.clear_profile_cache()
    assert not b._cache

def test_long_bypass_and_strided():
    x=np.arange(32000,dtype='f')[::2]
    assert b.profile(x)==b._compute_profile(x)
    assert b.profile(x.copy())==b.profile(x)
    assert len(b._cache)==1
    x=np.ones(b._CACHE_MAX_SAMPLES+1,dtype='f')
    assert b.profile(x)==b._compute_profile(x)
    assert len(b._cache)==1

def test_parallel():
    from concurrent.futures import ThreadPoolExecutor
    x=np.random.default_rng(4).normal(size=16000).astype('f')
    with ThreadPoolExecutor(4) as pool:
        results=list(pool.map(b.profile,[x.copy() for _ in range(20)]))
    assert all(r==b._compute_profile(x) for r in results)
    assert len(b._cache)==1
