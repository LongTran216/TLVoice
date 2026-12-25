"""Shared structural validation of native ASR word evidence.

Segment-only evidence remains supported. Content review may lack confidence;
recovery projections require it. No inference about acoustic correctness.
"""
import math


def finite_number(value):
    try:
        return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)
    except OverflowError:
        return False


def valid_word_evidence(row, duration=None, *, require_probability=True):
    text = getattr(row, 'text', None)
    if not isinstance(text, str):
        return False
    words = getattr(row, 'words', None)
    if words is None:
        return True
    if not isinstance(words, (list, tuple)):
        return False
    last = 0.
    parts = []
    for word in words:
        a, b = (getattr(word, key, None) for key in ('start', 'end'))
        token = getattr(word, 'word', None)
        p = getattr(word, 'probability', None)
        if not (finite_number(a) and finite_number(b) and last <= a < b
                and (duration is None or b <= duration)
                and isinstance(token, str) and token.strip()):
            return False
        if (require_probability or p is not None) and not (finite_number(p) and 0 <= p <= 1):
            return False
        parts.append(token)
        last = b
    return not words or ''.join(''.join(parts).split()) == ''.join(text.split())
