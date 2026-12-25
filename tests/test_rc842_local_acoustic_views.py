import numpy as np
from vnvoice.recovery_strategy import materially_distinct_view

def test_polarity_and_gain_equivalent():
    a=np.sin(np.arange(32000)*.04).astype('f')
    assert not materially_distinct_view(a,-2*a)

def test_quiet_local_change_not_masked_by_loud_context():
    a=np.sin(np.arange(32000)*.04).astype('f')
    a[6400:9600]*=.01
    b=a.copy(); b[6400:9600]=.01*np.sin(np.arange(3200)*.13)
    assert materially_distinct_view(a,b)

def test_local_suppression():
    a=np.sin(np.arange(32000)*.04).astype('f'); a[6400:9600]*=.01
    b=a.copy(); b[6400:9600]=0
    assert materially_distinct_view(a,b)

def test_local_gain_only():
    a=np.sin(np.arange(32000)*.04).astype('f'); b=a.copy(); b[6400:9600]*=.9
    assert not materially_distinct_view(a,b)

def test_tiny_numerical_residue():
    a=np.sin(np.arange(32000)*.04).astype('f'); a[6400:9600]=0
    b=a.copy(); b[6400:9600]=1e-8*np.sin(np.arange(3200)*.13)
    assert not materially_distinct_view(a,b)
