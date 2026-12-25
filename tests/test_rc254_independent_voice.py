from dataclasses import replace
import numpy as np
import pytest
from vnvoice.speaker_quality import CueAssessment, SpeakerTurnIndex, silent_rival_clear
from vnvoice.speaker_diarization import SpeakerTurn
from vnvoice.speech_timing import SpeechTiming, cue_evidence
from vnvoice.speaker_identity import binary_decision
from vnvoice.voice_classifier import LABELS, UNKNOWN, analyze_cues

R=(0,2000)
A=CueAssessment('A',.5,True,False,('B',))
E=SpeechTiming(0,1200,1200,1,('trailing_gap',),((0,1200),))

def index(b=1500, a=1300):
    return SpeakerTurnIndex([SpeakerTurn(0,a,'A'),SpeakerTurn(b,2000,'B')])

def test_silent_rival():
    assert silent_rival_clear(R,A,E,index())
    assert binary_decision(R,A,(LABELS[0],.97),replace(E,silent_rival_clear=True))==((LABELS[0],.97),'silent_rival_cleared')
    assert binary_decision(R,A,(LABELS[0],.94),replace(E,silent_rival_clear=True))[0][0]==UNKNOWN

@pytest.mark.parametrize('idx,assessment,evidence',[(index(b=1250),A,E),(index(a=1100),A,E),(index(),replace(A,overlap=True),E),(index(),A,replace(E,spans_ms=())),(index(),A,replace(E,speech_ms=1000))])
def test_fail_closed(idx,assessment,evidence):
    assert not silent_rival_clear(R,assessment,evidence,idx)

def test_rival_during_second_span():
    ev=SpeechTiming(0,1800,1500,2,(),((0,1200),(1500,1800)))
    assert not silent_rival_clear(R,A,ev,index())

def test_cue_evidence_preserves_spans():
    assert cue_evidence([(0,16000),(24000,32000)],32000,200).spans_ms==((200,1200),(1700,2200))

def test_pipeline_cache_is_not_contaminated(tmp_path,monkeypatch):
    import wave
    p=tmp_path/'x.wav'
    with wave.open(str(p),'wb') as w:
        w.setparams((1,2,16000,0,'NONE','not compressed'));w.writeframes(np.full(32000,3000,dtype='<i2').tobytes())
    monkeypatch.setattr('vnvoice.speaker_identity_verify.verify_with_local_model',lambda *a,**k:{})
    monkeypatch.setattr('vnvoice.speaker_turn_context.recover_turn_votes',lambda *a,**k:{})
    results=analyze_cues(p,[R,R],classifier=lambda x:[.97,.03],gate=lambda x:[(0,19200)],identity_assessments=[A,replace(A,alternatives=())],speaker_turns=index().ordered)
    assert results.timing[0].silent_rival_clear and not results.timing[1].silent_rival_clear
