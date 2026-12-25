import numpy as np
import pytest
from vnvoice.background_intelligence import profile, _WINDOW, _OUTSIDE


def reference(audio):
    x = np.asarray(audio, dtype=np.float32)
    if x.ndim != 1 or len(x)<640 or not np.isfinite(x).all() or not np.any(x):
        return dict(kind='unknown', outside_band_ratio=0., spectral_flux=0.)
    n=len(x)//640
    indices=np.linspace(0,n-1,min(n,128),dtype=int)
    frames=x[indices[:,None]*640+np.arange(640)]
    power=np.abs(np.fft.rfft(frames*np.hanning(640),axis=1))**2
    freqs=np.fft.rfftfreq(640,1/16000)
    totals=power.sum(axis=1)
    active=totals>max(1e-12,float(totals.max())*.001)
    p=power[active]; totals=totals[active]
    if not len(p): return dict(kind='unknown',outside_band_ratio=0.,spectral_flux=0.)
    normalized=p/totals[:,None]
    ratio=float(np.median(normalized[:,(freqs<75)|(freqs>6500)].sum(axis=1)))
    flux=float(np.median(np.abs(np.diff(normalized,axis=0)).sum(axis=1))) if len(p)>1 else 0.
    kind='out_of_band' if ratio>=.55 else 'variable_spectrum' if flux>=.65 else 'stable_spectrum'
    return dict(kind=kind,outside_band_ratio=round(ratio,4),spectral_flux=round(flux,4))

@pytest.mark.parametrize('n',[0,639,640,641,16000,81920,82560,200003])
def test_equivalence(n):
    rng=np.random.default_rng(n)
    for x in [rng.normal(0,.1,n).astype('f'),np.zeros(n),np.sin(np.arange(n)*.03),rng.normal(size=n*2)[::2]]:
        before=x.copy()
        assert profile(x)==reference(x)
        np.testing.assert_array_equal(x,before)

def test_constants_read_only():
    assert not _WINDOW.flags.writeable and not _OUTSIDE.flags.writeable

def test_invalid():
    for x in [np.ones((640,2)),np.full(640,np.nan),np.full(640,np.inf)]:
        assert profile(x)==reference(x)
