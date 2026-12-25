import numpy as np
import pytest
from vnvoice.acoustic_intelligence import local_quiet_gain, quiet_islands


def reference_gain(x, min_ac_rms=.0015):
    frames=x[:len(x)//1600*1600].reshape(-1,1600)
    peaks=np.max(np.abs(frames),axis=1)
    if np.max(np.abs(x))<.20: return x
    ac=frames-frames.mean(axis=1,keepdims=True)
    rms=np.sqrt(np.mean(ac*ac,axis=1))
    quiet=(peaks>=.004)&(peaks<.08)&(rms>=min_ac_rms)
    edges=np.flatnonzero(np.diff(np.r_[False,quiet,False]))
    result=None
    for a,b in zip(edges[::2],edges[1::2]):
        if b-a<3: continue
        lo,hi=int(a)*1600,int(b)*1600
        gain=min(2.,.12/float(peaks[a:b].max()))
        if gain<=1.05: continue
        if result is None: result=x.copy()
        env=np.full(hi-lo,gain,dtype=np.float32)
        env[:800]=np.linspace(1,gain,800,dtype=np.float32)
        env[-800:]=np.linspace(gain,1,800,dtype=np.float32)
        result[lo:hi]=x[lo:hi]*env
    return x if result is None else result

@pytest.mark.parametrize('amplitude,blocks',[(.012,3),(.07,100),(.04,500),(.001,10)])
def test_gain_matches_reference(amplitude,blocks):
    x=(amplitude*np.sin(np.arange((blocks+5)*1600+117)*.13)).astype('f')
    x[:3200]*=0; x[:1600]=.3*np.sin(np.arange(1600)*.1)
    x[-3200:]=.3*np.sin(np.arange(3200)*.17)
    before=x.copy(); expected=reference_gain(x); actual=local_quiet_gain(x)
    np.testing.assert_array_equal(actual,expected)
    np.testing.assert_array_equal(x,before)
    assert (actual is x)==(expected is x)

@pytest.mark.parametrize('readonly',[False,True])
def test_quiet_islands_preserves_source(readonly):
    x=(.006*np.sin(np.arange(16000)*.1)).astype('f'); x[:1600]*=20
    before=x.copy(); x.flags.writeable=not readonly
    assert quiet_islands(x)==[(1600,16000)]
    np.testing.assert_array_equal(x,before)
