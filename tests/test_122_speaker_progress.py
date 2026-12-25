from dataclasses import dataclass
from vnvoice.speaker_quality import assess_cues
from vnvoice.progress_events import ProgressTracker
from vnvoice.speaker_diarization import SpeakerTurn
import pytest

@dataclass
class Cue:
    start_ms: int
    end_ms: int

def test_clear_speaker():
    a = assess_cues([Cue(0,1000)], [SpeakerTurn(0,1000,'A')])[0]
    assert a.speaker == 'A' and not a.ambiguous and not a.overlap

def test_conflicting_overlaps():
    a = assess_cues([Cue(0,1000)], [SpeakerTurn(0,900,'A'),SpeakerTurn(100,1000,'B')])[0]
    assert a.ambiguous and a.overlap

def test_unknown_no_evidence():
    a = assess_cues([Cue(0,1000)], [])[0]
    assert a.score is None and a.ambiguous

def test_progress_unknown_and_monotonic():
    events=[]; t=ProgressTracker(events.append)
    assert t.report('load').percent is None
    assert t.report('asr',1,10).percent==10
    assert t.report('asr',0,10).percent==10
    assert t.report('asr',10,10).percent==99
    assert t.report('speaker',1,2).percent==50
    assert len(events)==5

def test_progress_rejects_invalid():
    with pytest.raises(ValueError): ProgressTracker().report('asr',2,1)
