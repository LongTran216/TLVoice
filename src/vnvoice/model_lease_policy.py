"""Shared idle retention policy; no inference settings or background model loads.

Memory thresholds apply to available RAM *after* loading. Unknown telemetry
never extends retention. Reuse means a successful cache hit, not a progress
heartbeat. All lease mutations remain under the existing MODEL_LOCK.
"""
import math

GIB = 2**30


def idle_seconds(snapshot, profile, *, reused=False, tts=False):
    if profile == 'eco':
        return 0
    if snapshot is None:
        return 0 if not tts else 90
    available = snapshot.get('available')
    if (not isinstance(available, (int, float)) or isinstance(available, bool)
            or (isinstance(available, float) and not math.isfinite(available)) or available < 0):
        return 0
    total = snapshot.get('total')
    if total is not None and (not isinstance(total, (int, float)) or isinstance(total, bool)
            or (isinstance(total, float) and not math.isfinite(total)) or total <= 0 or total < available):
        return 0
    if tts and total and total <= 9*GIB:
        # Balanced cache on 8 GB systems: retain briefly only when there is
        # a comfortable free-RAM margin; never pin VieNeu through pressure.
        if available < 2.5*GIB:
            return 0
        if available < 3.5*GIB:
            return 15
        return 30 if reused else 20
    if available < (4 if tts else 5)*GIB:
        return 0
    if available < 6*GIB:
        return 30
    if available < 8*GIB:
        return 60 if reused else 45
    return 180 if reused else 90


def windows_model_token(path):
    """POSIX identity already includes ctime; Windows needs actual change time."""
    import os
    if os.name != 'nt': return 0
    from .source_digest_memo import change_token
    return change_token(path)
