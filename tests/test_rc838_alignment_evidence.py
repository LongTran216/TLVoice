import pytest
from vnvoice.cue_alignment import propose, propose_speech_alignment, TimingProposal
from vnvoice.shared_alignment_evidence import evidence_for_cues
from vnvoice.vietnamese_alignment import AlignedWord as W, align_cue_to_words
from vnvoice.video_tools import Cue

@pytest.mark.parametrize('words', [
    [W('xin',500,850),W('chào',800,1200)],
    [W('xin',500,1100),W('chào',800,1200)],
])
def test_overlapping_words_not_alignment(words):
    cues=[Cue(100,900,'xin chào')]
    assert propose(cues,words)==[]
    assert propose_speech_alignment(cues,words)[0]==[]
    assert evidence_for_cues(words,[Cue(0,1500,'xin chào')])==([],0)
    assert align_cue_to_words('xin chào',words) is None

def test_valid_adjacent_words():
    words=[W('xin',500,800),W('chào',800,1200)]
    cues=[Cue(100,900,'xin chào')]
    assert propose(cues,words)==[TimingProposal(0,500,1200)]
    assert propose_speech_alignment(cues,words)[0]==[TimingProposal(0,500,1200)]
    assert evidence_for_cues(words,[Cue(0,1500,'xin chào')])==(words,1)
    assert align_cue_to_words('xin chào',words)==(500,1200)

def test_simple_repeat_ambiguous():
    words=[W('xin',100,200),W('chào',200,300),W('xin',500,600),W('chào',600,700)]
    assert align_cue_to_words('xin chào',words) is None
    assert align_cue_to_words('xin chào',words,earliest_ms=400)==(500,700)

def test_simple_long_gap_rejected():
    assert align_cue_to_words('xin chào',[W('xin',100,200),W('chào',1000,1200)]) is None
