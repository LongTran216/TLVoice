"""Shared estimated ASS karaoke clock for Qt preview (not forced alignment)."""
from .video_tools import karaoke_word_durations


def karaoke_phase(text: str, duration_ms: int, elapsed_ms: int) -> float | None:
    timings = karaoke_word_durations(text, duration_ms)
    if not timings or elapsed_ms < 0:
        return None
    remaining = elapsed_ms / 10
    for i, length in enumerate(timings):
        if remaining < length:
            return i + remaining / length
        remaining -= length
    return float(len(timings))


def sweep_cursor_end(text: str, start: int, end: int, fraction: float) -> int:
    """Return a UTF-16 cursor position without splitting surrogate pairs."""
    word = text.encode('utf-16-le')[start*2:end*2].decode('utf-16-le')
    prefix = word[:int(len(word)*max(0., min(1., fraction)))]
    return start + len(prefix.encode('utf-16-le')) // 2
