"""Conservative routing gates for an optional raw-PCM recovery pass.

Amplitude and spectrum differences are *not* speech evidence. The gate only
prevents a second inference on an effectively identical audio view.
"""

def materially_distinct_view(original, enhanced, threshold=.15):
    # An identical object cannot provide an independent acoustic view.
    if original is enhanced: return False
    import numpy as np
    a=np.asarray(original,dtype=np.float32); b=np.asarray(enhanced,dtype=np.float32)
    if a.ndim!=1 or a.shape!=b.shape or not a.size: return False
    if not np.isfinite(a).all() or not np.isfinite(b).all(): return False
    if not np.any(b): return False  # enhanced path already fell back to raw
    # Ignore DC-only input and pure constant gain: neither is an independent
    # waveform. Compare demeaned, RMS-normalized signals conservatively.
    x=a-a.mean(); y=b-b.mean()
    nx=float(np.linalg.norm(x)); ny=float(np.linalg.norm(y))
    if nx<1e-6 or ny<1e-6: return False
    # Polarity inversion is acoustically equivalent for magnitude-based ASR.
    sign = -1.0 if float(np.dot(x,y)) < 0 else 1.0
    if float(np.linalg.norm(x/nx-sign*y/ny))>=threshold:
        return True
    # A loud context can hide a changed quiet region in the global norm.
    # Compare local 200 ms windows, retaining the global polarity. Ignore
    # negligible numerical residuals, not quiet but representable PCM.
    # Half-window overlap avoids masking a quiet patch across a block edge.
    # Include a final full window rather than dropping a short remainder.
    width=min(3200,len(a))
    starts=list(range(0,len(a)-width+1,1600))
    if starts[-1]!=len(a)-width: starts.append(len(a)-width)
    global_ratio=ny/nx
    if width < 1600:
        return False
    # Bounded batches avoid a full overlapping-window copy for long clips.
    offsets=np.arange(width)
    for first in range(0,len(starts),32):
        indices=np.asarray(starts[first:first+32])[:,None]+offsets
        u=a[indices]; v=b[indices]
        u-=u.mean(axis=1,keepdims=True); v-=v.mean(axis=1,keepdims=True)
        nu=np.linalg.norm(u,axis=1); nv=np.linalg.norm(v,axis=1)
        floor=1e-5 * width**.5
        active=np.maximum(nu,nv)>=floor
        if np.any(active & (np.minimum(nu,nv)<floor)): return True
        if not np.any(active): continue
        u=u[active]; v=v[active]; nu=nu[active]; nv=nv[active]
        ratio=(nv.astype(float)/nu)/global_ratio
        if np.any((ratio>=1.8)|(ratio<=1/1.8)): return True
        if np.any(np.linalg.norm(u/nu[:,None]-sign*v/nv[:,None],axis=1)>=threshold):
            return True
    return False
