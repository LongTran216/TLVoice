import numpy as np
from vnvoice.tonal_interference import reduce_tone
from vnvoice.acoustic_intelligence import recovery_view


def tone(f,a,n=32000):
    return (a*np.sin(2*np.pi*f*np.arange(n)/16000)).astype(np.float32)


def test_stationary_tone_preserves_other_components():
    clean=tone(440,.025)+tone(730,.015)
    x=clean+tone(2713.7,.12); old=x.copy()
    y=reduce_tone(x)
    assert y is not x and y.dtype==x.dtype and y.shape==x.shape
    assert np.sqrt(np.mean((y-clean)**2))<.0002
    np.testing.assert_array_equal(x,old)
    enhanced,route=recovery_view(x)
    assert route=='coherent_tone_reduction'
    np.testing.assert_allclose(enhanced,clean*3,atol=.001)


def test_pure_tone_refused():
    x=tone(2700,.12)
    assert reduce_tone(x) is x


def test_variable_tone_refused():
    x=tone(440,.025)+np.concatenate((tone(2700,.12,16000),tone(3100,.12,16000)))
    assert reduce_tone(x) is x


def test_amplitude_modulation_refused():
    x=tone(440,.025)+tone(2700,.12)*(1+tone(3,.5))
    assert reduce_tone(x) is x


def test_guardrails():
    for x in (tone(440,.12),tone(2700,.12,8000),tone(2700,.12,192001),np.full(32000,np.nan,dtype=np.float32),np.ones(32000,dtype=np.float32)):
        assert reduce_tone(x) is x
