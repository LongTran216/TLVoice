import wave
import pytest
from test_rc940_conflict_verification import hypothesis, Model, wav, Cue, DecodeBudget, verify_conflicts

@pytest.mark.parametrize('start,end',[(.5996,1.1),(.6,1.1004)])
def test_submillisecond_crossing_is_not_support(tmp_path,start,end):
    with wave.open(str(wav(tmp_path/'a.wav')),'rb') as f:
        r=verify_conflicts(Model([[hypothesis(start,end,'乙',.95)]]),f,{(1000,1500,1000,1500,'甲','乙')},[Cue(1000,1500,'甲')],'zh',DecodeBudget(1,2))
    assert r['examples'][0]['status']=='inconclusive'
    assert not r['replacement_proposals']

def test_exact_proposal_preserves_original_and_cue(tmp_path):
    cues=[Cue(1000,1500,'甲')]
    with wave.open(str(wav(tmp_path/'a.wav')),'rb') as f:
        r=verify_conflicts(Model([[hypothesis(.6,1.1,'乙',.95)]]),f,{(1000,1500,1000,1500,'甲','乙')},cues,'zh',DecodeBudget(1,2))
    assert r['replacement_proposals']==[dict(start_ms=1000,end_ms=1500,expected_text='甲',replacement_text='乙',requires_review=True,source='decode')]
    assert cues[0].text=='甲'

def test_shifted_has_no_exact_proposal(tmp_path):
    with wave.open(str(wav(tmp_path/'a.wav')),'rb') as f:
        r=verify_conflicts(Model([[hypothesis(.7,1.2,'乙',.95)]]),f,{(1000,1500,1100,1600,'甲','乙')},[Cue(1000,1500,'甲')],'zh',DecodeBudget(1,3))
    assert r['examples'][0]['status']=='supports_alternative'
    assert not r['replacement_proposals']
