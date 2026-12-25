import numpy as np
from vnvoice.acoustic_intelligence import recovery_view
from vnvoice.asr_checkpoint import RECOVERY_EPOCHS


def tone(freq, amp, n=16000):
    return (amp*np.sin(2*np.pi*freq*np.arange(n)/16000)).astype(np.float32)


def test_dc_biased_quiet_speech_alternate():
    x=tone(440,.008)+.30; original=x.copy()
    y,route=recovery_view(x)
    assert route=='dc_corrected_gain'
    assert y.shape==x.shape and y.dtype==np.float32
    np.testing.assert_allclose(y,tone(440,.024),atol=2e-7)
    np.testing.assert_array_equal(x,original)
    assert abs(y.mean())<1e-6


def test_negative_bias():
    y,route=recovery_view(tone(440,.008)-.30)
    assert route=='dc_corrected_gain' and np.max(np.abs(y))<.025


def test_not_dc_route_for_clipping_flat_or_rumble():
    for x in (np.ones(16000,dtype=np.float32),np.full(16000,.3,dtype=np.float32),tone(25,.008)+.3):
        y,route=recovery_view(x)
        assert route!='dc_corrected_gain' and len(y)==len(x)
        assert np.isfinite(y).all()


def test_variable_bias_not_treated_as_constant():
    x=tone(440,.008)+np.repeat(np.array([.25,.35],dtype=np.float32),8000)
    assert recovery_view(x)[1]!='dc_corrected_gain'


def test_cache_epoch():
    assert RECOVERY_EPOCHS['gap-packed-v2']=='18.0.48rc848'
    assert RECOVERY_EPOCHS['gap-independent-v2']=='18.0.48rc848'
    assert RECOVERY_EPOCHS['lyrics-v1']=='18.0.6rc368'
