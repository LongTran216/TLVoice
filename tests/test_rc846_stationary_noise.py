import numpy as np
from vnvoice.stationary_noise import reduce_stationary_noise
from vnvoice.acoustic_intelligence import recovery_view


def sample():
    rng=np.random.default_rng(846)
    noise=rng.normal(0,.012,48000).astype(np.float32)
    clean=np.zeros_like(noise)
    t=np.arange(32000)/16000
    clean[8000:40000]=.25*np.sin(2*np.pi*500*t)
    return clean,noise


def test_broadband_reference_reduces_noise_and_preserves_signal():
    clean,noise=sample(); x=clean+noise; before=x.copy()
    y=reduce_stationary_noise(x)
    assert y is not x and y.shape==x.shape and y.dtype==x.dtype
    assert np.sqrt(np.mean(y[:7000]**2)) < .85*np.sqrt(np.mean(x[:7000]**2))
    assert np.mean((y-clean)**2)<np.mean(noise**2)
    assert np.dot(y,clean)/np.dot(clean,clean)>.95
    np.testing.assert_array_equal(x,before)


def test_no_contrast_and_tonal_reference_unchanged():
    clean,noise=sample()
    assert reduce_stationary_noise(noise) is noise
    x=clean+.012*np.sin(2*np.pi*900*np.arange(len(clean))/16000).astype(np.float32)
    assert reduce_stationary_noise(x) is x


def test_invalid_and_clipped_unchanged():
    for x in (np.zeros(1000,np.float32),np.ones(32000,np.float32),np.full(32000,np.nan,np.float32)):
        assert reduce_stationary_noise(x) is x


def test_recovery_route():
    clean,noise=sample(); x=clean+noise
    y,route=recovery_view(x)
    assert route=='stationary_noise_reduction' and len(y)==len(x)
