import wave
import pytest
from test_rc940_conflict_verification import hypothesis, Model, wav, Cue, DecodeBudget, verify_conflicts

@pytest.mark.parametrize('competitor', [(.5,.8,'甲',.5),(.9,1.2,'甲',.99),(.5,.8,'乙',.99)])
def test_rejected_cross_boundary_blocks_support(tmp_path, competitor):
    with wave.open(str(wav(tmp_path/'a.wav')),'rb') as f:
        r=verify_conflicts(Model([[hypothesis(.6,1.1,'乙',.95),hypothesis(*competitor)]]),f,{(1000,1500,1000,1500,'甲','乙')},[Cue(1000,1500,'甲')],'zh',DecodeBudget(1,2))
    e=r['examples'][0]
    assert e['status']=='inconclusive' and e['rejected_overlap_rows']==1
    assert r['calls']==1 and e['matched_text'] is None

@pytest.mark.parametrize('competitor', [(.1,.3,'甲',.5),(1.2,1.4,'甲',.99)])
def test_disjoint_rejected_row_does_not_block(tmp_path, competitor):
    with wave.open(str(wav(tmp_path/'a.wav')),'rb') as f:
        r=verify_conflicts(Model([[hypothesis(.6,1.1,'乙',.95),hypothesis(*competitor)]]),f,{(1000,1500,1000,1500,'甲','乙')},[Cue(1000,1500,'甲')],'zh',DecodeBudget(1,2))
    assert r['examples'][0]['status']=='supports_alternative'
    assert r['examples'][0]['rejected_overlap_rows']==0

def test_malformed_overlapping_word_blocks(tmp_path):
    bad=hypothesis(.7,.9,'甲',.9)
    bad.words[0].word='丙'
    with wave.open(str(wav(tmp_path/'a.wav')),'rb') as f:
        r=verify_conflicts(Model([[hypothesis(.6,1.1,'乙',.95),bad]]),f,{(1000,1500,1000,1500,'甲','乙')},[Cue(1000,1500,'甲')],'zh',DecodeBudget(1,2))
    assert r['examples'][0]['status']=='inconclusive' and r['examples'][0]['rejected_overlap_rows']==1
