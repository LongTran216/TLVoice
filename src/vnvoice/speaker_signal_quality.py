"""Cheap PCM diagnostics; not a speech detector or calibrated SNR estimator."""
import numpy as np


def signal_quality(samples):
    x=np.asarray(samples,dtype=np.float64)
    if x.ndim!=1 or not x.size or not np.isfinite(x).all():
        return {'usable':False,'reason':'invalid_pcm'}
    centered=x-np.mean(x)
    rms=float(np.sqrt(np.mean(centered**2)))
    clipping=float(np.mean(np.abs(x)>=.999))
    frames=centered[:x.size//320*320].reshape(-1,320)
    levels=np.sqrt(np.mean(frames**2,axis=1)) if len(frames) else np.array([rms])
    active=float(np.mean(levels>=max(.003,float(np.max(levels))*.1)))
    reason='clipping' if clipping>.005 else 'low_ac_energy' if rms<.003 else 'sparse_signal' if active<.25 else ''
    return {'usable':not reason,'reason':reason,'ac_rms':rms,'clipping_fraction':clipping,'active_fraction':active,'dc_offset':float(np.mean(x))}
