import pytest
from vnvoice.speaker_identity import binary_context_decisions, reconcile_binary
from vnvoice.speaker_quality import CueAssessment
from vnvoice.speech_timing import SpeechTiming
from vnvoice.voice_classifier import LABELS, UNKNOWN


def fixture():
    r=[(0,1500),(2000,3500),(4000,4700),(5000,6500)]
    a=[CueAssessment('A',.96,False,False)]*4
    v=[(LABELS[0],.97),(LABELS[0],.96),(LABELS[0],.81),(LABELS[0],.98)]
    t=[SpeechTiming(x,y,y-x,1,()) for x,y in r]
    return r,a,v,t


def test_context_recovers_agreeing_short_vote():
    d,p=binary_context_decisions(*fixture())
    assert d[2]==((LABELS[0],.81),'context_corroborated')
    assert p['A'][0]==LABELS[0]
    assert reconcile_binary(*fixture())[0]==[x[0] for x in d]

@pytest.mark.parametrize('case',['opposite','unknown','conflict','overlap','competing','other_speaker','duplicate','distant','too_short','no_future','weak_sherpa','bad_timing','missing_vad','multi_span'])
def test_context_refuses_unsafe_propagation(case):
    r,a,v,t=fixture()
    if case=='opposite': v[2]=(LABELS[1],.81)
    if case=='unknown': v[2]=(UNKNOWN,.81)
    if case=='conflict': t[1]=SpeechTiming(2000,3500,1500,1,('voice_conflict',))
    if case=='overlap': a[2]=CueAssessment('A',.96,False,True)
    if case=='competing': a[2]=CueAssessment('A',.96,False,False,('B',))
    if case=='other_speaker': a[2]=CueAssessment('B',.96,False,False)
    if case=='duplicate': r[1]=r[0];t[1]=t[0]
    if case=='distant': r[3]=(40000,41500);t[3]=SpeechTiming(40000,41500,1500,1,())
    if case=='too_short': t[2]=SpeechTiming(4000,4400,400,1,())
    if case=='no_future': r[3]=(3600,3900);t[3]=SpeechTiming(3600,3900,300,1,())
    if case=='weak_sherpa': a[2]=CueAssessment('A',.84,False,False)
    if case=='bad_timing': t[2]=SpeechTiming(3900,4700,700,1,())
    if case=='missing_vad': t[2]=None
    if case=='multi_span': t[2]=SpeechTiming(4000,4700,600,2,())
    d,_=binary_context_decisions(r,a,v,t)
    assert d[2][0][0]==UNKNOWN


def test_direct_votes_survive_mixed_cluster():
    r,a,v,t=fixture();v[0]=(LABELS[1],.99)
    d,p=binary_context_decisions(r,a,v,t)
    assert not p and d[0][0]==v[0] and d[1][0]==v[1]


def test_reference_scoring_reports_wrong_and_unknown(tmp_path,monkeypatch):
    import sys
    from pathlib import Path
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]/'scripts'))
    from audit_speaker_binary import audit, score_reference
    report=audit(*fixture())
    ref=tmp_path/'reference.csv'
    ref.write_text('start_ms,end_ms,label\n4000,4700,male\n0,1500,female\n',encoding='utf-8')
    metrics=score_reference(report,ref)
    assert metrics['rc247']['unknown']==1 and metrics['current']['correct']==1
    assert metrics['current']['wrong']==1
    ref.write_text('start_ms,end_ms,label\n1,2,male\n',encoding='utf-8')
    with pytest.raises(ValueError): score_reference(report,ref)
