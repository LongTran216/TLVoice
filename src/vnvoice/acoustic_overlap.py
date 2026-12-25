"""Acoustic overlap adapter; requires actual acoustic detector inference."""
from dataclasses import dataclass
from math import isfinite

@dataclass(frozen=True)
class OverlapRegion:
    start_ms: int
    end_ms: int
    score: float

def normalize_predictions(predictions, threshold=.65, minimum_ms=100):
    if not 0 <= threshold <= 1: raise ValueError('Invalid threshold')
    out=[]
    for start,end,score in predictions:
        if not all(isfinite(float(x)) for x in (start,end,score)):
            raise ValueError('Non-finite prediction')
        start,end,score=int(start),int(end),float(score)
        if start < 0 or end < start or not 0 <= score <= 1: raise ValueError('Invalid prediction')
        if score >= threshold and end-start >= minimum_ms:
            out.append(OverlapRegion(start,end,score))
    return sorted(out,key=lambda x:(x.start_ms,x.end_ms))

def detect_with_model(audio_path, detector, **options):
    if detector is None: raise RuntimeError('Acoustic detector model not configured')
    return normalize_predictions(detector(audio_path), **options)
