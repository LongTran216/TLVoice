from dataclasses import replace
from vnvoice.story_ai_checkpoint import valid_reply
from vnvoice.story_scene_ai import scene_review
from vnvoice.story_ai_evaluation import evaluate
from test_rc466_scene_ai import fixture, reply
import pytest

def run(fn,**kw):
    source,rows=fixture()
    return scene_review(source,rows,endpoint='x',model='x',request=fn,probe=False,**kw)

def test_verifier_only_receives_positive_targets():
    targets=[]
    def request(*a,**kw):
        targets.append(a[2]['targets']);return reply()
    _,s=run(request)
    assert targets==[[1,3],[3]] and s['accepted']==1

def test_malformed_cache_not_accepted():
    assert not valid_reply({'results':[{'id':3,'speaker':'A','evidence':'bad'}]})
    assert not valid_reply({'results':[None]})
    assert valid_reply({'results':[{'id':3,'speaker':None}]})

def test_corrupt_cache_fallback(tmp_path):
    p=tmp_path/'cache';p.write_text('not sqlite')
    rows,s=run(lambda *a,**k:reply(),checkpoint=p,cache_identity='x')
    assert s['checkpoint_error'] and s['accepted']==1 and s['calls']==2

def test_cache_write_failure(monkeypatch,tmp_path):
    from vnvoice.story_ai_checkpoint import Checkpoint
    def fail(*a):raise OSError('disk full')
    monkeypatch.setattr(Checkpoint,'put',fail)
    _,s=run(lambda *a,**k:reply(),checkpoint=tmp_path/'cache',cache_identity='x')
    assert s['checkpoint_error'] and s['accepted']==1

def test_oversized_report():
    _,rows=fixture();rows=[replace(rows[1],start=0,end=6000,text='a'*6000)]
    _,s=scene_review('a'*6000,rows,endpoint='x',model='x',probe=False,request=lambda *a,**k:pytest.fail('unexpected request'))
    assert s['eligible']==s['skipped_targets']==1 and s['total_groups']==0

def test_budget_state():
    _,s=run(lambda *a,**k:reply(),budget=1)
    assert s['budget_exhausted'] and s['remaining_groups']==1

def test_paired_evaluation():
    source,rows=fixture();out=[replace(r) for r in rows];out[1].speaker='Mã Thống';out[3].speaker='Mã Thống'
    gold=[{'start':rows[i].start,'end':rows[i].end,'speaker':n} for i,n in [(1,'La Thiên'),(3,'Mã Thống')]]
    s=evaluate(source,rows,out,gold)
    assert s['fixed']==s['regressed']==1 and s['net_correct']==0 and s['complete_alignment']
    with pytest.raises(ValueError):evaluate(source,rows,out,gold+gold)
