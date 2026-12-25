"""Bounded conservative spectral attenuation on an alternate ASR view.
Requires a stable quiet broadband reference and louder contrasting frames.
Not a speech classifier or source separator.
"""
import numpy as np


def reduce_stationary_noise(audio):
    x = np.asarray(audio, dtype=np.float32)
    if x.ndim != 1 or not 16000 <= x.size <= 192000 or not np.isfinite(x).all():
        return x
    if np.max(np.abs(x)) >= .98:
        return x
    n, hop = 512, 256
    window = np.hanning(n)
    padded = np.pad(x, (hop, hop + (-len(x)) % hop), mode='reflect')
    frames = np.lib.stride_tricks.sliding_window_view(padded, n)[::hop]
    spec = np.fft.rfft(frames * window, axis=1)
    power = np.abs(spec)**2
    energy = power.sum(axis=1)
    # Only complete interior frames may establish a noise reference.
    interior = energy[1:-2]
    floor = float(np.quantile(interior, .25))
    if floor < 1e-5 or float(np.quantile(interior, .75)) < 4 * floor:
        return x
    quiet = (energy <= 1.5 * floor) & (energy >= .5 * floor)
    quiet[:1] = False; quiet[-2:] = False
    # Require a sustained reference, not scattered inter-word troughs.
    edges = np.flatnonzero(np.diff(np.r_[False, quiet, False]))
    runs = [(a,b) for a,b in zip(edges[::2], edges[1::2]) if b-a >= 12]
    if not runs:
        return x
    ref = np.concatenate([power[a:b] for a,b in runs], axis=0)
    noise = ref.mean(axis=0)
    # Broadband only: reject tonal/voiced reference and unstable subbands.
    bands = np.array_split(noise[4:-4], 8)
    means = np.array([v.mean() for v in bands])
    if means.min() <= 0 or means.max() > 8 * means.min() or noise.max() > .08 * noise.sum():
        return x
    for a,b in runs:
        sub = power[a:b].mean(axis=0)
        ratios = np.array([v.mean() for v in np.array_split(sub[4:-4], 8)]) / means
        if np.any((ratios < .4) | (ratios > 2.5)):
            return x
    # Never mute a bin: amplitude floor .65 (about -3.74 dB).
    gain = np.sqrt(np.clip(1 - .8 * noise[None,:] / np.maximum(power, 1e-12), .65**2, 1))
    reconstructed = np.fft.irfft(spec * gain, n=n, axis=1)
    out, norm = _overlap_add_half_hop(reconstructed, window, len(padded))
    y = (out[hop:hop+len(x)] / norm[hop:hop+len(x)]).astype(np.float32)
    if not np.isfinite(y).all() or np.max(np.abs(y)) >= .98:
        return x
    return y


def _overlap_add_half_hop(frames, window, length):
    """50% overlap: each output block receives at most two frame halves.

    Add the earlier frame first, preserving the scalar overlap-add order.
    No per-frame Python loop or repeated window-square calculation.
    """
    hop = len(window) // 2
    count = len(frames)
    out = np.zeros(length)
    norm = np.zeros(length)
    if not count:
        return out, norm
    blocks = out[:(count+1)*hop].reshape(count+1, hop)
    weights = norm[:(count+1)*hop].reshape(count+1, hop)
    squared = window**2
    blocks[1:] = frames[:, hop:] * window[hop:]
    weights[1:] = squared[hop:]
    blocks[:-1] += frames[:, :hop] * window[:hop]
    weights[:-1] += squared[:hop]
    return out, norm
