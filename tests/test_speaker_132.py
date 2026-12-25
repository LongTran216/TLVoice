from pathlib import Path
import pytest
from vnvoice.speaker_diarization import speaker_python, engine_ready, assign_speakers, SpeakerTurn

def test_speaker_engines_are_explicit():
    assert speaker_python('sherpa_onnx')
    for backend in ('speechbrain','pyannote'):
        with pytest.raises(ValueError): speaker_python(backend)
        assert not engine_ready(backend)
    with pytest.raises(ValueError): speaker_python('wespeaker')
    assert not engine_ready('wespeaker')

def test_assign_speaker_by_overlap():
    class Cue:
        start_ms = 1000
        end_ms = 2000
    assert assign_speakers([Cue()], [SpeakerTurn(900, 1500, 'Speaker 1'), SpeakerTurn(1500, 2100, 'Speaker 2')]) == ['Chưa rõ']  # Equal support is ambiguous; never arbitrarily choose a speaker.
