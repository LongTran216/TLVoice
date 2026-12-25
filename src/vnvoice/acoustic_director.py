"""Cheap per-region acoustic routing; heuristics, not noise/music classifiers."""
import numpy as np


def rank_views(mono, stereo=None, *, bandpass=True):
    """Order remaining views, never discard one on acoustic evidence alone.

    Stereo cancellation/imbalance can justify trying a channel before bandpass.
    The thresholds are routing heuristics, not calibrated speech probabilities.
    """
    x=np.asarray(mono,dtype=np.float32)
    def rms(v):
        return float(np.sqrt(np.mean(v*v,dtype=np.float64))) if v.size else 0.
    base=rms(x)
    order=['bandpass'] if bandpass else []
    info={'mono_rms':base,'stereo_priority':False}
    if stereo is not None:
        st=np.asarray(stereo,dtype=np.float32)
        if st.ndim!=2 or st.shape!=(len(x),2): raise ValueError('Stereo region shape mismatch')
        l,r=rms(st[:,0]),rms(st[:,1])
        channels=['channel0','channel1'] if l>=r else ['channel1','channel0']
        # Prefer channels when downmix appears weak or energy is asymmetric.
        priority=max(l,r)>.002 and (base<.55*max(l,r) or min(l,r)<.35*max(l,r))
        info.update(left_rms=l,right_rms=r,stereo_priority=bool(priority))
        order=channels+order if priority else order+channels
    return order,info
