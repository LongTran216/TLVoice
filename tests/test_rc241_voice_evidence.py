import numpy as np
from vnvoice import voice_classifier as vc
from vnvoice.speaker_casting import analyze_speakers
from vnvoice.speaker_diarization import SpeakerTurn
from vnvoice.speech_timing import SpeechTiming
from vnvoice.speaker_identity import reconcile_groups
from vnvoice.speaker_quality import CueAssessment


def test_mixed_windows_are_explicit_conflict():
    diagnostics=[]
    preds=iter([[.99,.01],[.01,.99]])
    assert vc.vote_windows([None,None],lambda _:next(preds),diagnostics=diagnostics)[0]==vc.UNKNOWN
    assert diagnostics==['voice_conflict']


def test_profile_cannot_hide_conflicting_cue():
    regions=[(i*2000,i*2000+1500) for i in range(4)]
    assessments=[CueAssessment('A',.95,False,False)]*4
    results=[(vc.LABELS[0],.95)]*3+[(vc.UNKNOWN,.5)]
    timing=[SpeechTiming(a,b,1200,1,('voice_conflict',) if i==3 else ()) for i,(a,b) in enumerate(regions)]
    out,profiles=reconcile_groups(regions,assessments,results,timing)
    assert not profiles and all(label==vc.UNKNOWN for label,_ in out)


def test_casting_uses_neural_samples_once(monkeypatch):
    calls=[]
    def fake(source, regions, ffmpeg, **kw):
        calls.append(regions)
        result=vc.CueResults()
        for a,b in regions:
            result.append((vc.LABELS[1],.95))
            result.timing.append(SpeechTiming(a,b,b-a,1,()))
        return result
    monkeypatch.setattr(vc,'analyze_cues',fake)
    turns=[SpeakerTurn(0,2000,'A'),SpeakerTurn(0,2000,'A'),SpeakerTurn(4000,6000,'A'),SpeakerTurn(7000,7500,'B')]
    p=analyze_speakers('fake',turns)
    assert len(calls)==1 and calls[0]==[(0,2000),(4000,6000)]
    assert p[0].presentation==vc.LABELS[1] and not p[0].needs_review
    assert p[1].presentation==vc.UNKNOWN


def test_casting_rejects_conflict(monkeypatch):
    def fake(source,regions,ffmpeg,**kw):
        result=vc.CueResults()
        for i,(a,b) in enumerate(regions):
            result.append((vc.UNKNOWN,.5) if i==2 else (vc.LABELS[0],.95))
            result.timing.append(SpeechTiming(a,b,b-a,1,('voice_conflict',) if i==2 else ()))
        return result
    monkeypatch.setattr(vc,'analyze_cues',fake)
    assert analyze_speakers('fake',[SpeakerTurn(i*3000,i*3000+2000,'A') for i in range(3)])[0].presentation==vc.UNKNOWN


def test_original_audio_ignores_asr_bandpass(tmp_path,monkeypatch):
    import shutil,subprocess,pytest
    if not shutil.which('ffmpeg'): pytest.skip('FFmpeg missing')
    p=tmp_path/'test.wav'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','sine=frequency=45:duration=2',str(p)],check=True)
    samples=[]
    def classifier(x):
        samples.append(x.copy()); return np.array([.95,.05])
    for mode in ['off','bandpass']:
        monkeypatch.setenv('VNVOICE_SPEECH_FILTER',mode)
        vc.analyze_cues(p,[(0,1500)],classifier=classifier,gate=lambda x:[(0,len(x))])
    np.testing.assert_array_equal(samples[0],samples[1])
