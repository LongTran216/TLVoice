"""Bounded acoustic sample selection; not a speech/music classifier."""
import numpy as np


def sample_quality(x, rate=16000):
    """Rank usable samples by active-frame coverage and robust signal level."""
    x = np.asarray(x, dtype=np.float32)
    if x.ndim != 1 or len(x) < round(.8 * rate) or not np.isfinite(x).all():
        return None
    if np.mean(np.abs(x) >= .999) > .005:
        return None
    frame = max(1, round(.02 * rate))
    frames = x[:len(x)//frame*frame].reshape(-1, frame)
    rms = np.sqrt(np.mean(frames * frames, axis=1))
    return _rank_rms(rms)


def _rank_rms(rms):
    active = rms >= .003
    coverage = float(active.mean())
    if coverage < .6:
        return None
    level = float(np.percentile(rms[active], 20))
    # Saturate level benefit: loudness alone is not evidence of clean speech.
    return coverage * min(1., level / .025)


def select_context_samples(x, spans, rate=16000):
    """Choose two disjoint windows, never crossing a VAD boundary.

    Preserve temporal diversity; ranking never uses classifier predictions.
    """
    candidates = []
    seen = set()
    seen_spans = set()
    for lo, hi in spans:
        if not 0 <= lo < hi <= len(x):
            continue
        if (lo, hi) in seen_spans:
            continue
        seen_spans.add((lo, hi))
        # Reuse the same 20 ms frame statistics for overlapping, aligned
        # windows. Bound temporary allocations; unusual rates, nonfinite
        # samples and unaligned tail windows use the original scorer.
        frame = max(1, round(.02 * rate))
        span = x[lo:hi]
        stats = None
        if (isinstance(span, np.ndarray) and span.dtype == np.float32 and
                span.ndim == 1 and max(frame, round(.8*rate)) <= len(span) <= 30 * rate and
                rate > 0 and np.isfinite(span).all()):
            frames = span[:len(span)//frame*frame].reshape(-1, frame)
            rms = np.sqrt(np.mean(frames * frames, axis=1))
            clips = np.concatenate(([0], np.cumsum(np.count_nonzero(
                np.abs(frames) >= .999, axis=1), dtype=np.int64)))
            stats = rms, clips
        for size in (round(.8*rate), round(1.2*rate), round(2*rate)):
            if hi-lo < size:
                continue
            starts = list(range(lo, hi-size+1, max(1, round(.4*rate))))
            if starts[-1] != hi-size:
                starts.append(hi-size)
            for start in starts:
                end = start+size
                key = (start, end)
                if key in seen:
                    continue
                seen.add(key)
                if stats is not None and (start-lo) % frame == 0 and size % frame == 0 and size > 0:
                    a, b = (start-lo)//frame, (end-lo)//frame
                    rms, clips = stats
                    quality = None if (clips[b]-clips[a])/size > .005 else _rank_rms(rms[a:b])
                else:
                    quality = sample_quality(x[start:end], rate)
                if quality is not None:
                    candidates.append((start,end,quality))
    return [x[a:b] for a,b in _best_pair(candidates)]


def _best_pair(candidates):
    """Exact nonoverlapping pair ranking in O(n log n) for three window sizes.

    A sweep admits only left windows ending before the right starts. For each
    duration, an indexed prefix minimum over descending quality finds the
    earliest eligible left window among equal scores (including float ties).
    Original input indices preserve the old nested-loop tie order.
    """
    from bisect import bisect_left
    by_end = sorted(enumerate(candidates), key=lambda v: v[1][1])
    by_start = sorted(enumerate(candidates), key=lambda v: v[1][0])
    qualities = {}
    for a in candidates:
        qualities.setdefault(a[1]-a[0], set()).add(-a[2])
    qualities = {size: sorted(q) for size,q in qualities.items()}
    trees = {size: [None]*(len(q)+1) for size,q in qualities.items()}
    maxima = {}; cursor = 0; best = None
    for j, b in by_start:
        while cursor < len(by_end) and by_end[cursor][1][1] <= b[0]:
            i, a = by_end[cursor]; cursor += 1
            size = a[1]-a[0]
            maxima[size] = max(maxima.get(size, a[2]), a[2])
            k = bisect_left(qualities[size], -a[2])+1
            tree = trees[size]; value = (a[1],a[0],i,a)
            while k < len(tree):
                if tree[k] is None or value < tree[k]: tree[k] = value
                k += k & -k
        for size, maximum in maxima.items():
            # For a fixed left duration, the best quality maximizes first min,
            # then sum. A rounded sum may tie at a slightly smaller quality.
            target = (min(maximum,b[2]), maximum+b[2])
            q = qualities[size]; lo, hi = 0, len(q)
            while lo < hi:
                mid = (lo+hi)//2; level = -q[mid]
                if (min(level,b[2]), level+b[2]) >= target: lo = mid+1
                else: hi = mid
            value = None; k = lo; tree = trees[size]
            while k:
                if tree[k] is not None and (value is None or tree[k] < value): value = tree[k]
                k -= k & -k
            if value is None: continue
            _, _, i, a = value
            rank = (min(a[2],b[2]), (a[1]-a[0])+(b[1]-b[0]), a[2]+b[2], b[0]-a[1], -a[0], -i, -j)
            if best is None or rank > best[0]: best = (rank,a,b)
    return [] if best is None else [(a[0],a[1]) for a in best[1:]]
