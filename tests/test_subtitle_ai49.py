from vnvoice.subtitle_ai import split_karaoke_words, translate_cues
from vnvoice.video_tools import Cue

def test_words():
    assert split_karaoke_words('xin chào') == [(0, 3), (4, 8)]
    assert split_karaoke_words('😀 hi') == [(0, 2), (3, 5)]

def test_translation_identity_preserves_timing():
    cues = [Cue(0, 1200, 'hello', 100, 800)]
    out = translate_cues(cues, 'en', 'en')
    assert out == cues and out is not cues
