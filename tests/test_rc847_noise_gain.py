import numpy as np
from vnvoice.acoustic_intelligence import recovery_view, local_quiet_gain
from vnvoice.stationary_noise import reduce_stationary_noise


def fixture():
    rng=np.random.default_rng(847)
    x=rng.normal(0,.004,64000).astype(np.float32)
    t=np.arange(64000)/16000
    x[16000:32000]+=(.4*np.sin(2*np.pi*500*t[16000:32000])).astype(np.float32)
    x[32000:41600]+=(.025*np.sin(2*np.pi*700*t[32000:41600])).astype(np.float32)
    x[41600:48000]+=(.4*np.sin(2*np.pi*500*t[41600:48000])).astype(np.float32)
    return x


def test_combined_route_preserves_noise_and_loud_blocks():
    x=fixture(); before=x.copy(); reduced=reduce_stationary_noise(x)
    assert reduced is not x
    y,route=recovery_view(x)
    assert route=='stationary_noise_local_gain'
    np.testing.assert_array_equal(y[:32000],reduced[:32000])
    np.testing.assert_array_equal(y[41600:],reduced[41600:])
    np.testing.assert_allclose(y[33600:40000],2*reduced[33600:40000])
    np.testing.assert_array_equal(x,before)
    assert y.shape==x.shape and y.dtype==x.dtype


def test_residual_floor_guard():
    x=fixture(); reduced=reduce_stationary_noise(x)
    assert local_quiet_gain(reduced,min_ac_rms=.05) is reduced


def test_noise_only_quiet_region_not_boosted():
    x=fixture(); x[32000:41600]=np.random.default_rng(42).normal(0,.004,9600)
    y,route=recovery_view(x)
    assert route=='stationary_noise_reduction'
    np.testing.assert_array_equal(y,reduce_stationary_noise(x))
