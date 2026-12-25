import numpy as np
from vnvoice.speaker_casting import VoiceProfile
from vnvoice.speaker_director_pro import auto_bind
from vnvoice.speaker_modes import render_speaker_labels
from vnvoice.voice_classifier import vote_windows, UNKNOWN, LABELS
from vnvoice.speaker_identity import reconcile_groups
from vnvoice.speaker_quality import CueAssessment
from vnvoice.speech_timing import SpeechTiming

VOICES = [{'name':'A nam'}, {'name':'B nữ'}]

def test_conflicting_profiles_order_independent():
    profiles=[VoiceProfile('X','Thiên nam',.9),VoiceProfile('X','Thiên nữ',.9)]
    for p in (profiles, profiles[::-1]):
        assert auto_bind(['X'],p,VOICES,{}) == {}
        assert render_speaker_labels(['X'],p,'gender') == [UNKNOWN]
        assert auto_bind(['X'],p,VOICES,{'X':'manual'}) == {'X':'manual'}

def test_combined_label_conflict():
    p=[VoiceProfile('X','Thiên nam',.9)]
    assert auto_bind(['X · Nữ (ước lượng)'],p,VOICES,{}) == {}
    assert auto_bind(['X · Nam (ước lượng)'],p,VOICES,{}) == {'X · Nam (ước lượng)':'A nam'}

def test_model_profile_labels_supported():
    assert render_speaker_labels(['X'],[VoiceProfile('X',LABELS[1],.9)],'gender') == [LABELS[1]]

def test_strong_minority_veto():
    votes=iter([[.999,.001]]*4+[[.01,.99]])
    assert vote_windows([None]*5,lambda _:next(votes))[0] == UNKNOWN

def test_consistent_windows():
    assert vote_windows([None]*5,lambda _:[.95,.05])[0] == LABELS[0]

def test_group_conflicting_direct_vote_veto():
    regions=[(i*2000,i*2000+1500) for i in range(4)]
    timing=[SpeechTiming(a,b,1200,1,()) for a,b in regions]
    out,profiles=reconcile_groups(regions,[CueAssessment('X',.95,False,False)]*4,[(LABELS[0],.94)]*3+[(LABELS[1],.82)],timing)
    assert not profiles and all(v[0]==UNKNOWN for v in out)
