"""Conservative cross-language dynamics transfer, not emotion or pitch cloning."""
import numpy as np


def match_dynamics(target, source, rate=24000, source_rate=16000, strength=.65):
    """Transfer broad relative energy contours without changing samples count.

    Ignore silent/flat reference segments; do not boost silence or transfer F0.
    Source may contain music; use only with a clear dialogue track.
    """
    x = np.asarray(target, dtype=np.float32)
    s = np.asarray(source, dtype=np.float32)
    if (not 0 <= strength <= 1 or rate <= 0 or source_rate <= 0):
        raise ValueError('Thông số ngữ điệu không hợp lệ')
    if not strength or len(x)<rate*.35 or len(s)<source_rate*.35 or not np.isfinite(s).all() or not np.isfinite(x).all():
        return x.copy(), False
    def envelope(a, r):
        # Six broad regions minimum, at most 32, no per-syllable pitch mapping.
        n = min(32, max(6, round(len(a)/r/.15)))
        return np.array([np.sqrt(np.mean(b.astype(np.float64)**2)) for b in np.array_split(a,n)])
    e, t = envelope(s,source_rate), envelope(x,rate)
    if max(e)<.003 or max(t)<.003 or np.count_nonzero(e>max(e)*.15)<3:
        return x.copy(), False
    # Relative amplitude in voiced regions; silence is never amplified.
    def relative(a):
        active = a[a>max(a)*.15]
        return 20*np.log10(np.maximum(a, max(a)*.15)/np.median(active))
    u=np.linspace(0,1,len(t)); ref=np.interp(u,np.linspace(0,1,len(e)),relative(e))
    if np.ptp(ref)<3: return x.copy(), False
    db=np.clip((ref-relative(t))*strength,-4,3)
    db[t<max(t)*.15]=0
    gain=np.interp(np.linspace(0,1,len(x)),u,10**(db/20))
    y=x*gain
    peak=np.max(np.abs(y)); y*=min(1.,.98/max(float(peak),1e-9))
    return y.astype(np.float32), True
