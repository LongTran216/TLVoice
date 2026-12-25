from types import SimpleNamespace as S
import pytest
from test_rc121_coverage import row, Model
from test_rc149_pipeline_recovery import make_pcm, run

def candidate():
    old=row(0,3,'你走',-.1)
    old.words=[S(start=0,end=.7,word='你',probability=.95),S(start=2.2,end=3,word='走',probability=.95)]
    return old

@pytest.mark.parametrize('high_recall',[False,True])
def test_internal_gap_in_both_modes(tmp_path,high_recall):
    old=candidate(); m=Model(['你快走','你快走'])
    out,r=run(m,make_pcm(tmp_path,30),[old],[(0,48000)],30,high_recall=high_recall,internal_audit=True)
    assert out==[old] and m.calls==2
    assert r['completeness_planned']==1 and len(r['possible_omissions'])==1
    assert r['call_limit']==(8 if high_recall else 4)

@pytest.mark.parametrize('spans',[[],[(0,8000)],[(0,11200),(35200,48000)]])
def test_no_internal_evidence_no_extra_calls(tmp_path,spans):
    old=candidate(); m=Model([])
    out,r=run(m,make_pcm(tmp_path,3),[old],spans,3,internal_audit=True)
    assert out==[old] and m.calls==0 and r['completeness_planned']==0

def test_disagreement_preserves_original(tmp_path):
    old=candidate(); m=Model(['你快走','你慢走'])
    out,r=run(m,make_pcm(tmp_path,30),[old],[(0,48000)],30,internal_audit=True)
    assert out==[old] and not r['possible_omissions'] and r['completeness_unverified']==1


def test_standard_budget_does_not_expand(tmp_path):
    old=candidate(); m=Model(['你快走'])
    out,r=run(m,make_pcm(tmp_path,3),[old],[(0,48000)],3,internal_audit=True)
    assert out==[old] and m.calls==1
    assert r['completeness_deferred']==1 and not r['possible_omissions']
    assert r['decoded_seconds']<=r['audio_seconds_limit']==4


def test_standard_prioritizes_existing_weak_row(tmp_path):
    old=candidate(); weak=row(4,5,'原文',-1.4)
    m=Model(['','你快走'])
    out,r=run(m,make_pcm(tmp_path,10),[old,weak],[(0,48000),(64000,80000)],10,internal_audit=True)
    assert out==[old,weak] and m.calls==2
    assert r['uncertain_existing'][0]['original']=='原文'
    assert r['completeness_deferred']==1
