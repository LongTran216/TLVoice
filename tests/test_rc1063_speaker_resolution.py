"""Turn-level recovery must not bypass identity conflict admission."""
import numpy as np
import pytest
from dataclasses import replace
from vnvoice.speaker_turn_context import recover_turn_votes
from vnvoice.speaker_identity import binary_context_decisions
from vnvoice.speaker_diarization import SpeakerTurn
from vnvoice.speaker_quality import CueAssessment
from vnvoice.speech_timing import SpeechTiming
from vnvoice.voice_classifier import LABELS, UNKNOWN, CueResults


def setup(case):
    regions=[(1000,1500),(5000,6500)]
    a=[CueAssessment('A',.96,False,False), CueAssessment('B',.96,False,False)]
    v=CueResults(); v.extend([(LABELS[0],.90),(LABELS[1],.97)])
    t=[SpeechTiming(x,y,y-x,1,()) for x,y in regions]
    pcm=np.full(128000,1000,dtype=np.int16)
    turns=[SpeakerTurn(0,4000,'A'),SpeakerTurn(4000,8000,'B')]
    v.region_digests=['a','b']
    if case=='opposite': a[1]=replace(a[1],speaker='A'); turns[1]=replace(turns[1],speaker='A')
    if case=='matching': a[1]=replace(a[1],speaker='A'); v[1]=(LABELS[0],.97); turns[1]=replace(turns[1],speaker='A')
    if case=='conflict': a[1]=replace(a[1],speaker='A'); t[1]=replace(t[1],flags=('voice_conflict',))
    if case=='shared': v.region_digests=['a','a']
    if case=='missing_digest': v.region_digests=[None,'b']
    if case=='legacy': v.region_digests=[]
    if case=='overlap': regions[1]=(1200,1700); t[1]=SpeechTiming(1200,1700,500,1,()); v[1]=(LABELS[1],.97)
    if case=='ambiguous': a[0]=replace(a[0],ambiguous=True)
    if case=='short': t[0]=SpeechTiming(1000,1200,200,1,())
    if case=='weak': v[0]=(LABELS[0],.77)
    if case=='weak_opposite': a[1]=replace(a[1],speaker='A'); v[1]=(LABELS[1],.80); turns[1]=replace(turns[1],speaker='A')
    return regions,a,v,t,pcm,turns

@pytest.mark.parametrize('case',['opposite','conflict','shared','missing_digest','overlap','ambiguous','short','weak'])
def test_rejected_before_model_and_at_application(case):
    r,a,v,t,pcm,turns=setup(case)
    calls=[]
    def infer(x): calls.append('model'); return [.97,.03]
    def gate(x): calls.append('vad'); return [(0,len(x))]
    out=recover_turn_votes(r,a,v,t,pcm,turns,infer,gate,budget=2)
    assert 0 not in out and not calls
    before,_=binary_context_decisions(r,a,v,t)
    after,_=binary_context_decisions(r,a,v,t,turn_votes={0:(LABELS[0],.99)})
    assert after==before and after[0][0][0]==UNKNOWN

@pytest.mark.parametrize('case',['normal','matching','legacy','weak_opposite'])
def test_valid_recovery_keeps_direct_votes_and_bounds_confidence(case):
    r,a,v,t,pcm,turns=setup(case); calls=[]
    def infer(x): calls.append(1); return [.97,.03]
    out=recover_turn_votes(r,a,v,t,pcm,turns,infer,lambda x:[(0,len(x))],budget=2)
    assert out[0]==(LABELS[0],.90) and len(calls)==2
    before,_=binary_context_decisions(r,a,v,t)
    after,_=binary_context_decisions(r,a,v,t,turn_votes={0:(LABELS[0],.99)})
    assert after[0]==((LABELS[0],.90),'turn_corroborated') and after[1]==before[1]


def test_identity_veto_not_overridden_by_turn_vote():
    r,a,v,t,*_=setup('normal')
    d,_=binary_context_decisions(r,a,v,t,identity_verdicts={0:'identity_rival'},turn_votes={0:(LABELS[0],.90)})
    assert d[0][0][0]==UNKNOWN


def test_preflight_digest_mismatch():
    r,a,v,t,pcm,turns=setup('normal'); v.region_digests=['a']
    with pytest.raises(ValueError,match='PCM'):
        recover_turn_votes(r,a,v,t,pcm,turns,lambda x:[.97,.03],lambda x:[(0,len(x))])


def test_budget_saved_for_unconflicted_turn():
    r,a,v,t,pcm,turns=setup('opposite')
    r.append((9000,9500)); a.append(CueAssessment('C',.96,False,False))
    v.append((LABELS[0],.90)); v.region_digests.append('c')
    t.append(SpeechTiming(9000,9500,500,1,())); turns.append(SpeakerTurn(8000,12000,'C'))
    pcm=np.pad(pcm,(0,64000),constant_values=2000)
    calls=[]
    def infer(x): calls.append(round(float(x.mean())*32768)); return [.97,.03]
    out=recover_turn_votes(r,a,v,t,pcm,turns,infer,lambda x:[(0,len(x))],budget=2)
    assert out=={2:(LABELS[0],.90)} and calls==[2000,2000]


def test_invalid_row_key_does_not_restore_vote():
    r,a,v,t,*_=setup('normal')
    d,_=binary_context_decisions(r,a,v,t,turn_votes={0.0:(LABELS[0],.90)})
    assert d[0][0][0]==UNKNOWN
