from types import SimpleNamespace as S
import random
from vnvoice.speaker_casting import clean_turns, VoiceProfile, suggest_voices
from vnvoice.speaker_modes import conservative_labels
from vnvoice.speaker_director_pro import auto_bind
from vnvoice.speaker_diarization import SpeakerTurn


def test_shared_policy_all_modes():
    cues = [S(start_ms=0,end_ms=1000)]
    turns = [SpeakerTurn(0,750,'A'),SpeakerTurn(750,1000,'B')]
    profiles = [VoiceProfile('A','Thiên nam (ước lượng)',.7)]
    for mode, expected in [('speaker','Chưa rõ'),('gender','Chưa xác định'),('combined','Chưa rõ · Chưa xác định')]:
        labels, audit = conservative_labels(cues,turns,profiles,mode)
        assert labels == [expected] and audit[0].ambiguous


def test_sweep_matches_reference():
    rng = random.Random(59)
    for _ in range(100):
        turns = [SpeakerTurn(a:=rng.randrange(100),a+rng.randrange(1,25),rng.choice('ABC')) for _ in range(30)]
        expected = [t for t in turns if not any(t.speaker != u.speaker and u.start_ms < t.end_ms and u.end_ms > t.start_ms for u in turns)]
        assert clean_turns(turns) == sorted(expected,key=lambda t:t.start_ms)


def test_casting_rejects_conflicting_tags_and_unknown_roles():
    voices=[{'name':'A nam nữ'}, {'name':'B','tags':'nam'}]
    profiles=[VoiceProfile('A','Thiên nam (ước lượng)',.7)]
    assert suggest_voices(profiles,voices)[0].voice_suggestion == 'B'
    assert auto_bind(['A','Chưa rõ · Nam (ước lượng)'], profiles, voices, {}) == {'A':'B'}
    assert auto_bind(['A'], profiles, voices, {'A':'Manual'}) == {'A':'Manual'}
    assert auto_bind(['A'], profiles, voices, {'A':''}) == {'A':'B'}


def test_invalid_profile_score():
    assert auto_bind(['A'],[VoiceProfile('A','Thiên nam (ước lượng)',2)], [{'name':'nam'}],{}) == {}
