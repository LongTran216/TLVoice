import numpy as np
import pytest
from vnvoice.stationary_noise import _overlap_add_half_hop, reduce_stationary_noise

@pytest.mark.parametrize('count,tail', [(1,0),(2,0),(63,17),(750,0)])
def test_overlap_add_matches_reference(count,tail):
    rng=np.random.default_rng(993)
    frames=rng.normal(size=(count,512)); window=np.hanning(512)
    length=(count+1)*256+tail
    out=np.zeros(length); norm=np.zeros(length)
    for i,frame in enumerate(frames):
        a=i*256; out[a:a+512]+=frame*window; norm[a:a+512]+=window**2
    actual,weights=_overlap_add_half_hop(frames,window,length)
    np.testing.assert_array_equal(actual,out)
    np.testing.assert_array_equal(weights,norm)

def test_noise_route_output_unchanged(monkeypatch):
    from vnvoice import stationary_noise as m
    rng=np.random.default_rng(993); x=rng.normal(0,.004,128017).astype('f')
    x[32000:64000]+=.3*np.sin(np.arange(32000)*.15)
    old=x.copy(); actual=reduce_stationary_noise(x)
    def reference(frames,window,length):
        out=np.zeros(length); norm=np.zeros(length)
        for i,frame in enumerate(frames):
            a=i*256; out[a:a+512]+=frame*window; norm[a:a+512]+=window**2
        return out,norm
    monkeypatch.setattr(m,'_overlap_add_half_hop',reference)
    expected=reduce_stationary_noise(x)
    assert expected is not x
    np.testing.assert_array_equal(actual,expected)
    np.testing.assert_array_equal(x,old)
