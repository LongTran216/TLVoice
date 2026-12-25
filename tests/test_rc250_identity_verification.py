import numpy as np
import pytest
from vnvoice.speaker_identity_verify import verify_context
from vnvoice.speaker_identity import binary_context_decisions, reconcile_binary
from vnvoice.speaker_quality import CueAssessment
from vnvoice.speech_timing import SpeechTiming
from vnvoice.voice_classifier import LABELS, UNKNOWN, CueResults


def fixture():
    r=[(0,1500),(2000,3500),(4000,4700),(5000,6500)]
    a=[CueAssessment('A',.96,False,False)]*4
    v=[(LABELS[0],.97),(LABELS[0],.96),(LABELS[0],.81),(LABELS[0],.98)]
    t=[SpeechTiming(x,y,y-x,1,()) for x,y in r]
    pcm=np.zeros(6500*16,dtype=np.int16)
    for i,(x,y) in enumerate(r): pcm[x*16:y*16]=1000*(i+1)
    return r,a,v,t,pcm


def test_verified_context_and_no_extra_calls_for_direct():
    r,a,v,t,pcm=fixture(); calls=[]
    def infer(x): calls.append(len(x)); return [1.,0.]
    verdict=verify_context(r,a,v,t,pcm,infer)
    assert verdict=={2:'identity_verified'} and len(calls)==4
    d,_=binary_context_decisions(r,a,v,t,identity_verdicts=verdict)
    assert d[2]==((LABELS[0],.81),'identity_verified')
    v[2]=(LABELS[0],.97);calls.clear()
    assert verify_context(r,a,v,t,pcm,infer)=={} and not calls

@pytest.mark.parametrize('kind',['mismatch','incoherent','duplicate','budget','zero','bad_vector'])
def test_reject_unverified(kind):
    r,a,v,t,pcm=fixture()
    if kind=='duplicate': pcm[2000*16:3500*16]=pcm[:1500*16]
    if kind=='zero': pcm[4000*16:4700*16]=0
    def infer(x):
        mean=float(x.mean())*32768
        if kind=='mismatch' and 2900<mean<3100: return [0.,1.]
        if kind=='incoherent' and 1900<mean<2100: return [0.,1.]
        if kind=='bad_vector': return [np.nan,0]
        return [1.,0.]
    verdict=verify_context(r,a,v,t,pcm,infer,budget=2 if kind=='budget' else 32)
    assert verdict[2]!='identity_verified'
    d,_=binary_context_decisions(r,a,v,t,identity_verdicts=verdict)
    assert d[2][0][0]==UNKNOWN and d[0][0]==v[0]


def test_rival_veto():
    r,a,v,t,pcm=fixture(); r.append((7000,8500));a.append(CueAssessment('B',.99,False,False));v.append((LABELS[1],.98));t.append(SpeechTiming(7000,8500,1500,1,()))
    pcm=np.pad(pcm,(0,32000));pcm[7000*16:8500*16]=5000
    assert verify_context(r,a,v,t,pcm,lambda x:[1.,0.])[2]=='identity_rival'


def test_missing_verification_preserves_direct_only():
    r,a,v,t,_=fixture(); results=CueResults();results.extend(v);results.identity_verdicts={}
    assert reconcile_binary(r,a,results,t)[0][2][0]==UNKNOWN
    assert reconcile_binary(r,a,results,t)[0][0]==v[0]


def test_cancelled():
    from threading import Event
    r,a,v,t,pcm=fixture(); e=Event();e.set()
    with pytest.raises(InterruptedError):verify_context(r,a,v,t,pcm,lambda x:[1,0],cancel=e)


def test_analysis_passes_live_pcm_to_verifier(tmp_path,monkeypatch):
    import wave
    from vnvoice.voice_classifier import analyze_cues
    from vnvoice import speaker_identity_verify
    r,a,v,t,pcm=fixture()
    p=tmp_path/'sample.wav'
    with wave.open(str(p),'wb') as w:
        w.setnchannels(1);w.setsampwidth(2);w.setframerate(16000);w.writeframes(pcm.tobytes())
    def verify(regions,assessments,results,timing,audio,**kw):
        assert regions==r and assessments==a
        np.testing.assert_array_equal(audio,pcm)
        return {2:'identity_mismatch'}
    monkeypatch.setattr(speaker_identity_verify,'verify_with_local_model',verify)
    results=analyze_cues(p,r,classifier=lambda x:np.array([.97,.03]),gate=lambda x:[(0,len(x))],identity_assessments=a)
    assert results.identity_verdicts=={2:'identity_mismatch'}
