from types import SimpleNamespace as S
from vnvoice.speaker_quality import assess_cues
from vnvoice.speaker_diarization import SpeakerTurn
from vnvoice.speaker_casting import classify_pitch

def test_weak_embedding():
    a = assess_cues([S(start_ms=0,end_ms=1000)], [SpeakerTurn(0,1000,'A',.2)])[0]
    assert a.ambiguous and a.score == .2

def test_unknown_embedding_preserves_coverage():
    a = assess_cues([S(start_ms=0,end_ms=1000)], [SpeakerTurn(0,1000,'A')])[0]
    assert not a.ambiguous and a.score == 1

def test_unsorted_intervals():
    cues = [S(start_ms=1000,end_ms=2000), S(start_ms=0,end_ms=500)]
    turns = [SpeakerTurn(1000,2000,'B'),SpeakerTurn(0,500,'A')]
    assert [a.speaker for a in assess_cues(cues,turns)] == ['B','A']

def test_mixed_pitch():
    assert classify_pitch([110]*25+[260]*15)[0] == 'Chưa xác định'

def test_invalid_pitch():
    assert classify_pitch([float('nan')]*30)[0] == 'Chưa xác định'
