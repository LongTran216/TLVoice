import numpy as np
import pytest
from vnvoice.speaker_identity import binary_decision
from vnvoice.speaker_quality import CueAssessment
from vnvoice.speech_timing import SpeechTiming
from vnvoice.voice_classifier import LABELS, UNKNOWN, vote_windows

A=CueAssessment('A',.96,False,False)
@pytest.mark.parametrize('ms,score,expected',[(550,.96,LABELS[0]),(549,.99,UNKNOWN),(700,.94,UNKNOWN),(800,.86,LABELS[0])])
def test_short_corroboration(ms,score,expected):
    assert binary_decision((0,1000),A,(LABELS[0],score),SpeechTiming(0,ms,ms,1,()))[0][0]==expected

def test_short_requires_sherpa():
    assert binary_decision((0,1000),CueAssessment('Chưa rõ',None,True,False),(LABELS[0],.99),SpeechTiming(0,700,700,1,()))[0][0]==UNKNOWN

@pytest.mark.parametrize('flags,expected',[(('multiple_regions',),UNKNOWN),(('multiple_regions','strong_window_consensus'),LABELS[0]),(('multiple_regions','strong_window_consensus','voice_conflict'),UNKNOWN)])
def test_paused_speech(flags,expected):
    assert binary_decision((0,3000),A,(LABELS[0],.97),SpeechTiming(0,2500,1500,2,flags))[0][0]==expected

def test_strong_consensus_and_competing_speaker():
    d=[]
    vote_windows([np.zeros(12000)]*2,lambda x: [.97,.03],diagnostics=d)
    assert d==['strong_window_consensus']
    assert binary_decision((0,3000),CueAssessment('A',.96,False,False,('B',)),(LABELS[0],.97),SpeechTiming(0,2500,1500,2,('multiple_regions',*d)))[1]=='competing_speakers'

def test_audit_policy_comparison():
    import importlib.util
    from pathlib import Path
    spec=importlib.util.spec_from_file_location('audit_speaker_binary',Path(__file__).resolve().parents[1]/'scripts/audit_speaker_binary.py')
    module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    report=module.audit([(0,1000),(2000,3000)],[A,A],[(LABELS[0],.97),(LABELS[1],.98)],
                        [SpeechTiming(0,600,600,1,()),SpeechTiming(2000,3000,1000,1,('voice_conflict',))])
    assert report['previous_assigned']==0 and report['current_assigned']==1
    assert report['reasons']=={'short_corroborated':1,'conflicting_voice':1}
