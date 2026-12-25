import pytest
from vnvoice import voice_classifier as vc
from vnvoice.speaker_casting import analyze_speakers
from vnvoice.speaker_diarization import SpeakerTurn
from vnvoice.speech_timing import SpeechTiming


def test_prune_impossible_profiles(monkeypatch):
    def fail(*args, **kwargs):
        pytest.fail('No possible profile; classifier must not be called')
    monkeypatch.setattr(vc, 'analyze_cues', fail)
    turns = [SpeakerTurn(0,6000,'A'), SpeakerTurn(7000,8000,'B'), SpeakerTurn(9000,10000,'B')]
    profiles = analyze_speakers('fake', turns)
    assert all(p.presentation == vc.UNKNOWN and p.needs_review for p in profiles)


@pytest.mark.parametrize('flag', ['leading_gap', 'trailing_gap', 'multiple_regions'])
def test_flagged_opposite_vote_vetoes_profile(monkeypatch, flag):
    def fake(source, regions, ffmpeg, **kwargs):
        result = vc.CueResults()
        for i,(a,b) in enumerate(regions):
            result.append((vc.LABELS[int(i==2)], .95))
            result.timing.append(SpeechTiming(a,b,b-a,1,(flag,) if i==2 else ()))
        return result
    monkeypatch.setattr(vc,'analyze_cues',fake)
    turns=[SpeakerTurn(i*3000,i*3000+2000,'A') for i in range(3)]
    assert analyze_speakers('fake',turns)[0].presentation == vc.UNKNOWN


def test_flagged_agreement_does_not_become_positive_vote(monkeypatch):
    def fake(source,regions,ffmpeg,**kwargs):
        result=vc.CueResults()
        for i,(a,b) in enumerate(regions):
            result.append((vc.LABELS[0],.95))
            result.timing.append(SpeechTiming(a,b,b-a,1,('leading_gap',) if i else ()))
        return result
    monkeypatch.setattr(vc,'analyze_cues',fake)
    assert analyze_speakers('fake',[SpeakerTurn(0,2000,'A'),SpeakerTurn(3000,5000,'A')])[0].presentation==vc.UNKNOWN


@pytest.mark.parametrize('missing', ['result','timing'])
def test_incomplete_classifier_response_rejected(monkeypatch,missing):
    def fake(source,regions,ffmpeg,**kwargs):
        result=vc.CueResults()
        for a,b in regions:
            result.append((vc.LABELS[0],.95))
            result.timing.append(SpeechTiming(a,b,b-a,1,()))
        (result if missing=='result' else result.timing).pop()
        return result
    monkeypatch.setattr(vc,'analyze_cues',fake)
    with pytest.raises(ValueError,match='không khớp'):
        analyze_speakers('fake',[SpeakerTurn(0,2000,'A'),SpeakerTurn(3000,5000,'A')])
