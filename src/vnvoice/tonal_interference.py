"""Conservative coherent narrowband interference reduction for private ASR views.
Not a speech/music classifier. Refuse ambiguous or nonstationary signals.
"""
import numpy as np


def reduce_tone(audio):
    x = np.asarray(audio, dtype=np.float32)
    # Bound memory and computation; do not alter long/full source audio.
    if x.ndim != 1 or not 16000 <= len(x) <= 192000 or not np.isfinite(x).all():
        return x
    if np.max(np.abs(x)) >= .98:
        return x
    n = len(x)//4000
    frames = x[:n*4000].reshape(n,4000).astype(np.float64)
    power = np.abs(np.fft.rfft(frames*np.hanning(4000),axis=1))**2
    total = power.sum(axis=1)
    # High-frequency narrow tone only: avoid usual voice fundamental range.
    lo, hi = 450, 1375  # 1800–5500 Hz, 4 Hz bins
    bins = np.argmax(power[:,lo:hi+1],axis=1)+lo
    k = int(np.median(bins))
    if np.any(np.abs(bins-k)>1) or np.any(total<=1e-10):
        return x
    fraction = power[:,k-2:k+3].sum(axis=1)/total
    if np.min(fraction)<.25 or np.median(fraction)<.55:
        return x
    # Resolve frequency using full-window FFT with zero padding, then fit
    # a single coherent sinusoid. Variable pitch/amplitude fails residual gate.
    size = 1 << (len(x)*4-1).bit_length()
    spectrum = np.abs(np.fft.rfft(x*np.hanning(len(x)),n=size))
    a = max(1,int((k*4-8)*size/16000)); b = min(len(spectrum)-2,int((k*4+8)*size/16000))
    j = a+int(np.argmax(spectrum[a:b+1]))
    l,c,r = np.log(np.maximum(spectrum[j-1:j+2],1e-30))
    d = .5*(l-r)/(l-2*c+r) if l-2*c+r<0 else 0.
    f = (j+np.clip(d,-.5,.5))*16000/size
    t = np.arange(len(x),dtype=np.float64)*(2*np.pi*f/16000)
    basis = np.column_stack((np.sin(t),np.cos(t)))
    coef = np.linalg.lstsq(basis,x,rcond=None)[0]
    fitted = basis@coef
    residual = x-fitted
    # Reject a pure tone (no useful remaining signal), amplitude modulation,
    # and any result which does not consistently suppress the candidate.
    old = np.mean(frames**2,axis=1)
    new = np.mean(residual[:n*4000].reshape(n,4000)**2,axis=1)
    if np.min(new)<4e-6 or np.any(new>old*.80) or np.mean(new)>np.mean(old)*.60:
        return x
    after = np.abs(np.fft.rfft(residual[:n*4000].reshape(n,4000)*np.hanning(4000),axis=1))**2
    if np.any(after[:,k-2:k+3].sum(axis=1)>power[:,k-2:k+3].sum(axis=1)*.10):
        return x
    # Require the coherent tone amplitude to be stable across complete frames.
    local = np.sum(frames*basis[:n*4000,0].reshape(n,4000),axis=1)*2/4000
    local2 = np.sum(frames*basis[:n*4000,1].reshape(n,4000),axis=1)*2/4000
    amplitude = np.hypot(local,local2)
    if np.any(np.abs(amplitude-np.linalg.norm(coef))>np.linalg.norm(coef)*.15):
        return x
    if not np.isfinite(residual).all() or np.max(np.abs(residual))>=.98:
        return x
    return residual.astype(np.float32)
