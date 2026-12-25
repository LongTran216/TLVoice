from vnvoice.speaker_diarization import SpeakerTurn, assign_speakers
from types import SimpleNamespace

def test_assign_speakers():
    cues = [SimpleNamespace(start_ms=0,end_ms=2000), SimpleNamespace(start_ms=3000,end_ms=4000)]
    turns = [SpeakerTurn(0, 1900, 'Speaker 1')]
    assert assign_speakers(cues, turns) == ['Speaker 1', 'Chưa rõ']

def test_no_old_engines():
    from vnvoice.speaker_diarization import engine_ready
    assert not engine_ready('sherpa')
    assert not engine_ready('nemotron')
