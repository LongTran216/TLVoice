from vnvoice.video_tools import Cue
from inspect import signature
from vnvoice.subtitle_dubbing import render_subtitle_dubbing

def test_dubbing_accepts_voice_map():
    assert 'voice_map' in signature(render_subtitle_dubbing).parameters

def test_cue_can_carry_speaker_assignment():
    cue = Cue(0, 1000, 'Xin chào')
    cue.speaker = 'SPEAKER_00'
    assert cue.speaker == 'SPEAKER_00'
