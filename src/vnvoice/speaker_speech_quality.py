"""Bounded speech evidence for experimental speaker verification.

VAD occupancy includes model padding; it is neither SNR nor intelligibility.
No trimming: preserve the input and embedding cache semantics.
"""
from numbers import Integral
import numpy as np


def speech_quality(samples, detector):
    spans = detector(samples)
    valid = []
    for a, b in spans:
        if not isinstance(a, Integral) or not isinstance(b, Integral) or not 0 <= a < b <= len(samples):
            raise ValueError('VAD trả về vùng lời nói không hợp lệ.')
        valid.append((int(a), int(b)))
    merged = []
    for a, b in sorted(valid):
        if merged and a <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(b, merged[-1][1]))
        else:
            merged.append((a, b))
    count = sum(b-a for a,b in merged)
    fraction = count / len(samples) if len(samples) else 0.
    reason = 'insufficient_vad_speech' if count < 4800 or fraction < .25 else ''
    # Compare AC energy inside and outside VAD spans. This is a contrast
    # proxy, NOT SNR: noise can coexist with speech and VAD includes padding.
    contrast = None
    if count >= 4800 and len(samples)-count >= 3200:
        x = np.asarray(samples, dtype=np.float64)
        mask = np.zeros(len(x), dtype=bool)
        for a,b in merged: mask[a:b] = True
        speech, background = x[mask], x[~mask]
        if np.isfinite(x).all():
            def ac_power(z): return float(np.mean((z-z.mean())**2))
            contrast = float(np.clip(10*np.log10(max(ac_power(speech),1e-12)/max(ac_power(background),1e-12)), -60, 60))
    return {'usable': not reason, 'reason': reason, 'speech_fraction': fraction,
            'speech_ms': count / 16, 'speech_spans': len(merged),
            'speech_background_contrast_db': contrast}


def quiet_candidate(quality):
    # Never rescue DC, clipping, invalid PCM, or extremely weak signals.
    return (quality.get('reason') == 'low_ac_energy' and
            .0003 <= quality.get('ac_rms', 0) < .003 and
            quality.get('clipping_fraction', 1) <= .005)


def quiet_confirmed(evidence):
    return evidence['usable'] and evidence['speech_fraction'] >= .5



class LazySpeechGate:
    """Reuse the installed Silero detector and its process-local evidence cache."""
    def __init__(self, cancel=None):
        self._gate = None
        self._cancel = cancel

    def __call__(self, samples):
        if self._cancel is not None and self._cancel.is_set():
            raise InterruptedError("Đã hủy phân tích lời nói")
        if self._gate is None:
            from .voice_classifier import SpeechGate
            self._gate = SpeechGate()
        from .voice_classifier import call_speech_gate
        return call_speech_gate(self._gate, samples, self._cancel)
