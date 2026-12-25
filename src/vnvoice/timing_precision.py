"""11.5: conservative, non-destructive subtitle timing diagnostics.

Acoustic alignment is deliberately NOT inferred from text timestamps alone.
This module only compares trusted speech intervals against cue intervals.
"""
from dataclasses import dataclass
from statistics import median

@dataclass(frozen=True)
class TimingFinding:
    cue_index: int
    kind: str
    delta_ms: int
    message: str


def compare_speech_intervals(cues, speech_intervals, tolerance_ms=120):
    """Compare cue i with its corresponding verified speech interval i.

    Intervals must be pre-aligned by an external recognizer or human; no
    automatic index matching of unrelated ASR segments is attempted.
    """
    if len(cues) != len(speech_intervals):
        raise ValueError('Cues and verified speech intervals must have equal length')
    if tolerance_ms < 0:
        raise ValueError('tolerance_ms must be non-negative')
    findings, start_errors, end_errors = [], [], []
    for i, (cue, interval) in enumerate(zip(cues, speech_intervals), 1):
        begin, finish = map(int, interval)
        if begin < 0 or finish <= begin or cue.end_ms <= cue.start_ms:
            raise ValueError(f'Invalid interval at cue {i}')
        ds = int(cue.start_ms) - begin
        de = int(cue.end_ms) - finish
        start_errors.append(abs(ds)); end_errors.append(abs(de))
        if ds < -tolerance_ms:
            findings.append(TimingFinding(i, 'early', -ds, 'Phụ đề xuất hiện trước lời nói'))
        elif ds > tolerance_ms:
            findings.append(TimingFinding(i, 'late', ds, 'Phụ đề xuất hiện sau lời nói'))
        if de < -tolerance_ms:
            findings.append(TimingFinding(i, 'ends_early', -de, 'Phụ đề kết thúc trước lời nói'))
        elif de > tolerance_ms:
            findings.append(TimingFinding(i, 'ends_late', de, 'Phụ đề kết thúc sau lời nói'))
    return {
        'findings': findings,
        'median_start_absolute_error_ms': median(start_errors) if start_errors else None,
        'median_end_absolute_error_ms': median(end_errors) if end_errors else None,
        'checked': len(cues),
    }


def shift_cues(cues, offset_ms):
    """Return independent cue copies; positive offset delays captions."""
    from dataclasses import replace
    if any(c.start_ms + offset_ms < 0 or c.end_ms + offset_ms <= c.start_ms + offset_ms for c in cues):
        raise ValueError('Không thể dời: có câu bắt đầu trước 0 hoặc thời gian không hợp lệ.')
    return [replace(c, start_ms=c.start_ms + offset_ms, end_ms=c.end_ms + offset_ms) for c in cues]


def shift_cues_bounded(cues, offset_ms, duration_ms=0):
    """Reject out-of-range shifts atomically rather than clipping cue durations."""
    updated = shift_cues(cues, int(offset_ms))
    if duration_ms > 0 and any(c.end_ms > duration_ms for c in updated):
        raise ValueError('Không thể dời: có câu vượt quá thời lượng video. Hãy giảm mức dời.')
    return updated
