from vnvoice.speaker_diarization import SpeakerTurn, assign_speakers
from vnvoice.video_tools import Cue

def test_assign_maximum_overlap():
    cues = [Cue(0, 1500, 'a'), Cue(1500, 3000, 'b'), Cue(4000, 5000, 'c')]
    turns = [SpeakerTurn(0, 1200, 'A'), SpeakerTurn(1200, 3100, 'B')]
    assert assign_speakers(cues, turns) == ['A', 'B', 'Chưa rõ']

def test_empty_turns():
    assert assign_speakers([Cue(0, 1000, 'hello')], []) == ['Chưa rõ']
