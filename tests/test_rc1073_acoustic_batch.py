import numpy as np
from vnvoice.recovery_strategy import materially_distinct_view

def test_batch_boundary_and_tail():
    a=np.sin(np.arange(120123)*.04).astype('f')
    assert not materially_distinct_view(a,a.copy())
    for start in (51200, 117000):
        b=a.copy(); b[start:start+3000]*=.3
        assert materially_distinct_view(a,b)

def test_short_and_silent():
    a=np.zeros(20000,dtype='f')
    assert not materially_distinct_view(a,a.copy())
    a=np.sin(np.arange(1200)*.04).astype('f')
    assert not materially_distinct_view(a,2*a)
