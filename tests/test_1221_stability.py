from dataclasses import dataclass
import math
import pytest
from vnvoice.progress_events import ProgressTracker
from vnvoice.speaker_quality import assess_cues

@dataclass
class Span:
    start_ms: int
    end_ms: int
    speaker: str = 'A'

def test_stage_resets_and_unknown_progress():
    tracker = ProgressTracker()
    assert tracker.report('asr', 8, 10).percent == 80
    assert tracker.report('asr', 2, 10).percent == 80
    assert tracker.report('speaker', 1, 10).percent == 10
    assert tracker.report('download').percent is None
    assert tracker.report('speaker', 10, 10).percent == 99

def test_nonfinite_progress_rejected():
    tracker = ProgressTracker()
    for invalid in [float('nan'), float('inf'), -1]:
        with pytest.raises(ValueError): tracker.report('x', invalid, 10)

def test_duplicate_same_speaker_turns_not_double_counted():
    result = assess_cues([Span(0, 1000)], [Span(0, 900), Span(0, 900)])[0]
    assert result.score == 0.9
    assert result.overlap is False

def test_conflicting_intervals_flagged():
    result = assess_cues([Span(0, 1000)], [Span(0, 800, 'A'), Span(200, 900, 'B')])[0]
    assert result.overlap is True
    assert result.ambiguous is True

def test_unknown_speaker_flagged():
    assert assess_cues([Span(0, 1000)], [Span(0, 800, 'Chưa rõ')])[0].ambiguous

def test_bad_margin_rejected():
    with pytest.raises(ValueError): assess_cues([], [], ambiguity_margin=-0.1)
