"""Bounded spectral evidence for routing, not a speech/music classifier.
No source separation, no deletion of speech, and no timestamp changes.
"""
import numpy as np
from hashlib import sha256
from threading import RLock

# Immutable shared spectral constants: same 16 kHz / 40 ms policy.
_WINDOW = np.hanning(640)
_FREQS = np.fft.rfftfreq(640, 1/16000)
_OUTSIDE = (_FREQS < 75) | (_FREQS > 6500)
for _constant in (_WINDOW, _FREQS, _OUTSIDE):
    _constant.setflags(write=False)


# Cache only bounded windows; retain compact results, never PCM or array views.
# Exact content fingerprints prevent stale results after in-place edits.
_CACHE_MAX_SAMPLES = 128 * 640
_CACHE_MAX_ENTRIES = 256
from collections import OrderedDict
_cache = OrderedDict()
_cache_lock = RLock()


def clear_profile_cache():
    with _cache_lock:
        _cache.clear()


def profile(audio):
    x = np.asarray(audio, dtype=np.float32)
    if x.ndim != 1 or not 640 <= x.size <= _CACHE_MAX_SAMPLES:
        return _compute_profile(x)
    # Snapshot also ensures the computed value corresponds to the fingerprint.
    snapshot = x.tobytes()
    key = (x.size, sha256(snapshot).digest())
    with _cache_lock:
        hit = _cache.get(key)
        if hit is not None:
            _cache.move_to_end(key)
            return dict(hit)
    result = _compute_profile(np.frombuffer(snapshot, dtype=np.float32))
    with _cache_lock:
        _cache[key] = tuple(result.items())
        _cache.move_to_end(key)
        while len(_cache) > _CACHE_MAX_ENTRIES:
            _cache.popitem(last=False)
    return result


def _compute_profile(x):
    if x.ndim != 1 or len(x)<640 or not np.isfinite(x).all() or not np.any(x):
        return {'kind':'unknown','outside_band_ratio':0.,'spectral_flux':0.}
    # At most 128 evenly spaced 40 ms frames; bounded work for long clips.
    n = len(x)//640
    frames = x[:n*640].reshape(n, 640)
    if n > 128:
        indices = np.linspace(0, n-1, 128, dtype=int)
        frames = frames[indices]
    power = np.abs(np.fft.rfft(frames*_WINDOW,axis=1))**2
    totals = power.sum(axis=1)
    active = totals > max(1e-12,float(totals.max())*.001)
    p = power[active]; totals = totals[active]
    if not len(p): return {'kind':'unknown','outside_band_ratio':0.,'spectral_flux':0.}
    normalized = p/totals[:,None]
    ratio = float(np.median(normalized[:,_OUTSIDE].sum(axis=1)))
    flux = float(np.median(np.abs(np.diff(normalized,axis=0)).sum(axis=1))) if len(p)>1 else 0.
    kind = 'out_of_band' if ratio>=.55 else 'variable_spectrum' if flux>=.65 else 'stable_spectrum'
    return {'kind':kind,'outside_band_ratio':round(ratio,4),'spectral_flux':round(flux,4)}


def rank_remaining(order, evidence):
    """Prioritize an existing filtered view only for out-of-band dominance.
    Stereo priority is decided separately; never remove any candidate view.
    """
    return sorted(order,key=lambda v: v!='bandpass') if evidence['kind']=='out_of_band' else list(order)


def speech_band_view(audio):
    """Local zero-phase frequency weighting for VAD only, not isolation.
    Retain length and avoid hard spectral edges with smooth transitions.
    """
    x=np.asarray(audio,dtype=np.float32)
    if x.ndim!=1 or not len(x) or not np.isfinite(x).all(): return x
    pad=min(640,len(x)-1)
    y=np.pad(x,pad,mode='reflect') if pad else x
    freq=np.fft.rfftfreq(len(y),1/16000)
    weight=np.clip((freq-50)/50,0,1)*np.clip((7000-freq)/1000,0,1)
    out=np.fft.irfft(np.fft.rfft(y)*weight,n=len(y))
    return np.clip(out[pad:pad+len(x)],-1,1).astype(np.float32)
