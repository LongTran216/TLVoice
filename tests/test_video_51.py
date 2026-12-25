from types import SimpleNamespace
from vnvoice.subtitle_ai import clean_transcription_segments

def test_clean_transcription_segments():
    segments = [
        SimpleNamespace(start=0.0,end=1.4,text='  Xin   chào ',words=[]),
        SimpleNamespace(start=1.2,end=2.5,text='mọi người',words=[]),
        SimpleNamespace(start=2.5,end=3.0,text='mọi người',words=[]),
        SimpleNamespace(start=3.1,end=3.2,text=' ',words=[]),
    ]
    cues = clean_transcription_segments(segments)
    assert len(cues) == 2
    assert cues[0].text == 'Xin chào'
    assert cues[1].start_ms == 1400
    assert cues[1].end_ms == 2500

def test_word_timestamps_override_segment_bounds():
    word = SimpleNamespace(start=0.2,end=0.8,word="Hello",probability=.9)
    seg = SimpleNamespace(start=0,end=2,text='Hello',words=[word])
    assert clean_transcription_segments([seg])[0].start_ms == 200


def test_incomplete_native_word_retains_segment_bounds():
    seg = SimpleNamespace(start=0,end=2,text='Hello',words=[SimpleNamespace(start=.2,end=.8)])
    assert clean_transcription_segments([seg])[0].start_ms == 0
