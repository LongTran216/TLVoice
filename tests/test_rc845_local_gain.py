import numpy as np
from vnvoice.acoustic_intelligence import local_quiet_gain, recovery_view

def tone(amplitude,n):
    return (amplitude*np.sin(2*np.pi*500*np.arange(n)/16000)).astype(np.float32)

def test_short_sustained_quiet_run():
    x=np.concatenate([tone(.5,8000),tone(.01,4800),tone(.5,8000)])
    before=x.copy(); y=local_quiet_gain(x)
    np.testing.assert_array_equal(y[:8000],x[:8000]); np.testing.assert_array_equal(y[12800:],x[12800:])
    np.testing.assert_allclose(y[8800:12000],2*x[8800:12000])
    np.testing.assert_array_equal(x,before)
    assert y.shape==x.shape and y.dtype==x.dtype

def test_dc_and_silence_are_not_boosted():
    x=np.concatenate([tone(.5,8000),np.full(6400,.01,dtype=np.float32),np.zeros(6400,dtype=np.float32)])
    assert local_quiet_gain(x) is x

def test_partial_tail_not_counted_as_sustained():
    x=np.concatenate([tone(.5,8000),tone(.01,4799)])
    assert local_quiet_gain(x) is x

def test_recovery_view_uses_local_gain():
    x=np.concatenate([tone(.5,8000),tone(.01,6400),tone(.5,8000)])
    y,route=recovery_view(x)
    assert route=='speech_band_local_gain' and y.shape==x.shape
    assert np.max(np.abs(y[9600:12800]))>.019
