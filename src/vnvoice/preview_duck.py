"""Bounded narration envelope for approximate Qt playback ducking, not PCM mastering."""
from array import array
import math

STEP_MS = 50


def narration_envelope(path, cancel=None):
    import soundfile as sf
    import numpy as np
    levels = array('f')
    with sf.SoundFile(str(path)) as stream:
        if not 8000 <= stream.samplerate <= 192000 or not 1 <= stream.channels <= 8:
            raise ValueError('Định dạng âm thanh preview không phù hợp')
        if not 0 < len(stream) <= stream.samplerate * 12 * 3600:
            raise ValueError('Thời lượng track preview không phù hợp')
        # Chunk boundaries are exactly 50 ms for standard rates; use rate-derived time otherwise.
        step = max(1, round(stream.samplerate * STEP_MS / 1000))
        for block in stream.blocks(blocksize=step*20, dtype='float32', always_2d=True):
            if cancel is not None and cancel.is_set():
                raise InterruptedError('Đã hủy phân tích track')
            if not np.isfinite(block).all(): raise ValueError('Tín hiệu không hợp lệ')
            complete = len(block) // step
            if complete:
                windows = block[:complete*step].reshape(complete, step * stream.channels)
                levels.extend(np.sqrt(np.mean(windows**2, axis=1, dtype='float64')).tolist())
            if complete * step < len(block):
                levels.append(float(np.sqrt(np.mean(block[complete*step:]**2, dtype='float64'))))
        return levels, step*1000/stream.samplerate


def duck_factor(envelope, position_ms, narration_gain):
    """Approximate RMS compression, deterministic on seek; 300 ms release and 50 ms lookahead."""
    if not envelope or narration_gain <= 0 or position_ms < 0: return 1.
    levels, step = envelope
    index = int(position_ms / step)
    if index >= len(levels)+6: return 1.
    factor = 1.
    for j in range(max(0,index-6),min(len(levels),index+2)):
        rms = levels[j]*narration_gain
        compressed = max(.2, min(1., (.025/max(rms,.025))**(5/6)))
        # Blend preceding activity out over the release window.
        weight = max(0., 1.-max(0,index-j)/6)
        factor = min(factor, 1.-(1.-compressed)*weight)
    return factor
