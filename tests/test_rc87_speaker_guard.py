from dataclasses import replace
import pytest
from vnvoice.speaker_identity import reconcile_groups
from vnvoice.speaker_quality import CueAssessment
from vnvoice.speech_timing import SpeechTiming
from vnvoice.voice_classifier import LABELS, UNKNOWN

@pytest.mark.parametrize('score,timing',[(.4,SpeechTiming(0,1000,900,1,())),(.95,None),(.95,SpeechTiming(0,1000,100,1,())),(.95,SpeechTiming(0,1000,900,1,('multiple_regions',)))])
def test_direct_vote_requires_acoustic_support(score,timing):
    assert reconcile_groups([(0,1000)],[CueAssessment('A',score,False,False)],[(LABELS[0],.99)],[timing])[0]==[(UNKNOWN,0.)]

def test_clean_direct_vote():
    assert reconcile_groups([(0,1000)],[CueAssessment('A',.95,False,False)],[(LABELS[0],.99)],[SpeechTiming(0,1000,900,1,())])[0]==[(LABELS[0],.99)]

def test_retry_uses_whole_video_and_selected_rows():
    from pathlib import Path
    s=(Path(__file__).resolve().parents[1]/'src/vnvoice/main.py').read_text()
    assert "'gender', keys, old_labels, signature, rows=rows" in s
    assert 'final = [final[i] for i in rows]' in s
