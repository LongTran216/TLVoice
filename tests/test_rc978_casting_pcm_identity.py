import pytest
from vnvoice import voice_classifier as vc
from vnvoice.speaker_casting import analyze_speakers
from vnvoice.speaker_diarization import SpeakerTurn
from vnvoice.speech_timing import SpeechTiming
from vnvoice.speaker_identity import reconcile_groups
from vnvoice.speaker_quality import CueAssessment

@pytest.mark.parametrize('digests,expected', [(['a','a'],False),(['a','b'],True),(['a',None],False)])
def test_independent_casting(monkeypatch,digests,expected):
    def fake(source,regions,ffmpeg,**kw):
        assert kw['collect_pcm_identity']
        r=vc.CueResults(); r.region_digests=digests
        for a,b in regions:
            r.append((vc.LABELS[0],.95)); r.timing.append(SpeechTiming(a,b,b-a,1,()))
        return r
    monkeypatch.setattr(vc,'analyze_cues',fake)
    assert (not analyze_speakers('fake',[SpeakerTurn(0,2000,'A'),SpeakerTurn(3000,5000,'A')])[0].needs_review)==expected

def test_shared_pcm_across_groups(monkeypatch):
    def fake(source,regions,ffmpeg,**kw):
        r=vc.CueResults(); r.region_digests=['a','b','a','c']
        for a,b in regions:
            r.append((vc.LABELS[0],.95)); r.timing.append(SpeechTiming(a,b,b-a,1,()))
        return r
    monkeypatch.setattr(vc,'analyze_cues',fake)
    assert all(p.needs_review for p in analyze_speakers('fake',[SpeakerTurn(i*3000,i*3000+2000,'A' if i<2 else 'B') for i in range(4)]))

def test_flagged_opposite_vetoes_reconcile():
    regions=[(i*2000,i*2000+1500) for i in range(4)]
    timing=[SpeechTiming(a,b,1200,1,('leading_gap',) if i==3 else ()) for i,(a,b) in enumerate(regions)]
    out,p=reconcile_groups(regions,[CueAssessment('X',.95,False,False)]*4,[(vc.LABELS[0],.95)]*3+[(vc.LABELS[1],.95)],timing)
    assert not p and all(x[0]==vc.UNKNOWN for x in out)

def test_real_pcm_digest_on_local_cache(tmp_path):
    import numpy as np, wave, shutil
    if not shutil.which('ffmpeg'): pytest.skip('FFmpeg missing')
    p=tmp_path/'repeat.wav'
    x=(np.sin(np.arange(32000)*.1)*10000).astype('<i2')
    with wave.open(str(p),'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(16000); w.writeframes(x.tobytes()*2)
    r=vc.analyze_cues(p,[(0,2000),(2000,4000),(0,2000)],classifier=lambda x: np.array([.99,.01]),gate=lambda x:[(0,len(x))],collect_pcm_identity=True)
    assert len(r.region_digests)==3 and r.region_digests[0] is not None and len(set(r.region_digests))==1
