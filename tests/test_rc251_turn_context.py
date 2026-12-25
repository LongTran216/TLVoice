import numpy as np
import pytest
from vnvoice.speaker_turn_context import recover_turn_votes
from vnvoice.speaker_diarization import SpeakerTurn
from vnvoice.speaker_quality import CueAssessment
from vnvoice.speech_timing import SpeechTiming
from vnvoice.voice_classifier import LABELS, UNKNOWN, CueResults
from vnvoice.speaker_identity import reconcile_binary


def inputs():
    regions=[(1000,1500),(1500,2000)]
    assessments=[CueAssessment('A',1.,False,False)]*2
    results=CueResults(); results.extend([(LABELS[0],.90)]*2)
    timing=[SpeechTiming(a,b,b-a,1,()) for a,b in regions]
    audio=np.full(64000,1000,dtype=np.int16)
    turns=[SpeakerTurn(0,4000,'A')]
    return regions,assessments,results,timing,audio,turns


def test_short_cues_share_turn_votes():
    r,a,v,t,pcm,turns=inputs(); calls=[]
    def predict(x): calls.append(len(x)); return [.97,.03]
    v.turn_votes=recover_turn_votes(r,a,v,t,pcm,turns,predict,lambda x:[(0,len(x))],budget=2)
    assert v.turn_votes=={0:(LABELS[0],.90),1:(LABELS[0],.90)}
    assert len(calls)==2
    assert reconcile_binary(r,a,v,t)[0]==[(LABELS[0],.90)]*2
    assert r==[(1000,1500),(1500,2000)]

@pytest.mark.parametrize('case',['rival','boundary','conflict','weak','no_speech','bad_turn','budget','opposite'])
def test_reject(case):
    r,a,v,t,pcm,turns=inputs(); kwargs={}
    if case=='rival': turns.append(SpeakerTurn(2500,3000,'B'))
    if case=='boundary': turns=[SpeakerTurn(1200,4000,'A')]
    if case=='conflict': t=[SpeechTiming(x,y,y-x,1,('voice_conflict',)) for x,y in r]
    if case=='weak': v[:]=[(UNKNOWN,.70)]*2
    if case=='bad_turn': turns=[SpeakerTurn(0,4000,'A',.5)]
    if case=='budget': kwargs['budget']=1
    gate=lambda x:[] if case=='no_speech' else [(0,len(x))]
    pred=lambda x:[.03,.97] if case=='opposite' else [.97,.03]
    out=recover_turn_votes(r,a,v,t,pcm,turns,pred,gate,**kwargs)
    if case=='boundary': assert 0 not in out
    else: assert not out


def test_real_wav_integration(tmp_path,monkeypatch):
    import wave
    from vnvoice.voice_classifier import analyze_cues
    from vnvoice import speaker_identity_verify
    r,a,v,t,pcm,turns=inputs()
    p=tmp_path/'sample.wav'
    with wave.open(str(p),'wb') as w:
        w.setnchannels(1);w.setsampwidth(2);w.setframerate(16000);w.writeframes(pcm.tobytes())
    monkeypatch.setattr(speaker_identity_verify,'verify_with_local_model',lambda *args,**kw:{})
    def infer(x): return [.90,.10] if len(x)<16000 else [.97,.03]
    results=analyze_cues(p,r,classifier=infer,gate=lambda x:[(0,len(x))],identity_assessments=a,speaker_turns=turns)
    assert len(results.turn_votes)==2
    assert [e.speech_ms for e in results.timing]==[500,500]
