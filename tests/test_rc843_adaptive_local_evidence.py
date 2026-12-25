import numpy as np
from vnvoice.recovery_strategy import materially_distinct_view

def signal(n=32000):
    return np.sin(np.arange(n)*.04).astype('f')*.5

def test_strong_local_gain_not_equivalent():
    a=signal(); a[6400:9600]*=.01
    b=a.copy(); b[6400:9600]*=2
    assert materially_distinct_view(a,b)

def test_global_gain_still_equivalent():
    a=signal(); a[6400:9600]*=.01
    assert not materially_distinct_view(a,a*2)

def test_cross_block_quiet_patch():
    a=signal(); a[4800:8000]*=.01
    b=a.copy(); b[4800:8000]=.005*np.sin(np.arange(3200)*.13)
    assert materially_distinct_view(a,b)

def test_short_remainder_with_quiet_context():
    a=signal(33500); a[-3200:]*=.01
    b=a.copy(); b[-1500:]=.005*np.sin(np.arange(1500)*.13)
    assert materially_distinct_view(a,b)

def test_small_gain_change_still_equivalent():
    a=signal(); a[4800:8000]*=.01
    b=a.copy(); b[4800:8000]*=1.1
    assert not materially_distinct_view(a,b)
