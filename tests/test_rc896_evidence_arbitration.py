from types import SimpleNamespace as S
import pytest
from vnvoice.recovery_decision import compare_existing, timing_review
from test_rc121_coverage import row

@pytest.mark.parametrize('a,b',[(float('nan'),2),(1,float('inf')),(-1,1),(2,1),(True,2)])
def test_invalid_not_timing_conflict(a,b):
    old=row(1,3,'你好'); h=row(a,b,'你好')
    assert compare_existing(old,[h],0)=='invalid'
    assert 'hint_start_ms' not in timing_review(old,'retry',[h],0)

def test_overlapping_hypotheses():
    assert compare_existing(row(0,3,'你好'),[row(0,2,'你'),row(1,3,'好')],0)=='invalid'

def test_word_outside_segment():
    h=row(1,2,'你好'); h.words=[S(start=.8,end=2,word='你好',probability=.9)]
    assert compare_existing(row(1,2,'你好'),[h],0)=='invalid'

def test_valid_disagreement_still_routed():
    old=row(1,3,'你好')
    assert compare_existing(old,[row(1.5,3,'你好')],0)=='timing_conflict'
    assert compare_existing(old,[row(1,3,'再见')],0)=='content_conflict'
    assert compare_existing(old,[row(1,3,'你好')],0)=='agreement'

def test_isolated_same_text_routes_timing(tmp_path):
    from test_rc874_recovery_decision import Engine, audit, pcm
    old=row(0,3,'你好',score=-1.2)
    m=Engine([[row(.8,2.4,'你好')]])
    out,r=audit(pcm(tmp_path),m,[old])
    assert out==[old] and m.calls==1
    assert r['timing_review_candidates'][0]['reason']=='isolated_agrees_text_not_timing'

def test_isolated_weak_same_text_not_verified(tmp_path):
    from test_rc874_recovery_decision import Engine, audit, pcm
    old=row(0,3,'你好',score=-1.2)
    m=Engine([[row(0,3,'你好',score=-1.2)]])
    out,r=audit(pcm(tmp_path),m,[old])
    assert out==[old] and m.calls==1 and not r['timing_review_candidates']
    assert r['uncertain_existing'][0]['reason']=='weak_same_text_evidence'
