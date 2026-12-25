import numpy as np
import pytest
from threading import Event
from vnvoice.subtitle_dubbing import occupied_mix_peak

@pytest.mark.parametrize('mapped', [False, True])
def test_sparse_peak_exact(tmp_path, mapped):
    rng = np.random.default_rng(968)
    track = np.memmap(tmp_path/'track', dtype='float32', mode='w+', shape=(100000,)) if mapped else np.zeros(100000, np.float32)
    track[:] = 0
    spans = [(100,500), (200,300), (450,800), (90000,91000), (800,900)]
    for a,b in spans:
        track[a:b] += rng.uniform(-1,1,b-a).astype('float32')
    peak, scanned = occupied_mix_peak(track, spans[::-1], 73)
    assert peak == float(np.max(np.abs(track)))
    assert scanned == 1800
    if mapped: track._mmap.close()

def test_cancel():
    cancel = Event(); cancel.set()
    with pytest.raises(InterruptedError):
        occupied_mix_peak(np.zeros(20), [(0,10)], 5, cancel)

def test_cancellation_of_overlapping_samples():
    track = np.zeros(1000,np.float32)
    track[5:10] += .75
    track[5:10] -= .75
    assert occupied_mix_peak(track,[(5,10),(5,10)],3) == (0.,5)
