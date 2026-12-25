import numpy as np
import pytest
from vnvoice.speech_boundary_precision import _background_conflict

def tone(freq, amp, n=3200):
    return (amp*np.sin(2*np.pi*freq*np.arange(n)/16000)).astype(np.int16)

@pytest.mark.parametrize('freq,amp,expected',[(500,1000,True),(1000,1000,False),(500,1500,False),(500,500,True)])
def test_gain_changed_tone(freq,amp,expected):
    assert _background_conflict(tone(freq,amp),tone(500,500))==expected

def test_broadband_not_spectral_veto():
    rng=np.random.default_rng(1)
    flank=rng.normal(0,500,3200).astype(np.int16)
    edge=rng.normal(0,1000,3200).astype(np.int16)
    assert not _background_conflict(edge,flank)

def test_changing_tone_not_vetoed():
    edge=np.concatenate([tone(500,1000,1600),tone(1000,1000,1600)])
    assert not _background_conflict(edge,tone(500,500))
