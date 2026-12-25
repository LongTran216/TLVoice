from types import SimpleNamespace
import pytest
from vnvoice.speaker_modes import render_speaker_labels


def test_three_modes_and_unknown():
    profiles = [SimpleNamespace(speaker='Speaker 1', presentation='Thiên nam (ước lượng)', confidence=.7),
                SimpleNamespace(speaker='Speaker 2', presentation='Thiên nữ (ước lượng)', confidence=.7),
                SimpleNamespace(speaker='Speaker 3', presentation='Thiên nữ (ước lượng)', confidence=.2)]
    speakers = ['Speaker 1', 'Speaker 2', 'Speaker 3', 'Chưa rõ']
    assert render_speaker_labels(speakers, profiles, 'speaker') == speakers
    assert render_speaker_labels(speakers, profiles, 'gender') == ['Nam (ước lượng)', 'Nữ (ước lượng)', 'Chưa xác định', 'Chưa xác định']
    assert render_speaker_labels(speakers, profiles, 'combined') == ['Speaker 1 · Nam (ước lượng)', 'Speaker 2 · Nữ (ước lượng)', 'Speaker 3 · Chưa xác định', 'Chưa rõ · Chưa xác định']


def test_invalid_mode():
    with pytest.raises(ValueError):
        render_speaker_labels([], [], 'bad')
