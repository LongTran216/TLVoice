from dataclasses import replace
import threading
from vnvoice.story_scene_ai import scene_review
from vnvoice.story_ai_checkpoint import checkpoint_path
from test_rc466_scene_ai import fixture, reply


def runner(path, fn, **kw):
    source, rows=fixture()
    args=dict(endpoint='x', model='x', request=fn, probe=False, checkpoint=path, cache_identity='model-a')
    args.update(kw)
    return scene_review(source,rows,**args)


def test_budget_resume(tmp_path):
    p=tmp_path/'db'; calls=[]
    def req(*a,**k): calls.append(k['verify']);return reply()
    rows,s=runner(p,req,budget=1)
    assert s['calls']==1 and s['completed_groups']==0 and rows[3].speaker=='La Thiên'
    rows,s=runner(p,req,budget=1)
    assert calls==[False,True] and s['cached_calls']==1 and s['remaining_groups']==0 and rows[3].speaker=='Mã Thống'
    rows,s=runner(p,req,budget=0)
    assert s['calls']==0 and s['cached_calls']==2 and rows[3].speaker=='Mã Thống'


def test_failure_resume(tmp_path):
    p=tmp_path/'db'; calls=[]
    def req(*a,**k):
        calls.append(k['verify'])
        if k['verify']:raise OSError('offline')
        return reply()
    _,s=runner(p,req);assert s['failed'] and s['completed_groups']==0
    _,s=runner(p,lambda *a,**k:reply());assert s['calls']==1 and s['cached_calls']==1 and s['accepted']==1


def test_cancel_resume(tmp_path):
    p=tmp_path/'db'; cancel=threading.Event()
    def req(*a,**k):cancel.set();return reply()
    _,s=runner(p,req,cancel=cancel);assert s['cancelled'] and s['calls']==1
    _,s=runner(p,lambda *a,**k:reply());assert s['calls']==1 and s['accepted']==1


def test_model_change_invalidates(tmp_path):
    p=tmp_path/'db';runner(p,lambda *a,**k:reply())
    _,s=runner(p,lambda *a,**k:reply(),cache_identity='model-b');assert s['cached_calls']==0 and s['calls']==2


def test_manual_protection_and_context_change(tmp_path):
    p=tmp_path/'db';runner(p,lambda *a,**k:reply())
    text,rows=fixture();rows[3]=replace(rows[3],speaker='La Thiên',review='confirmed',method='manual')
    out,s=scene_review(text,rows,endpoint='x',model='x',request=lambda *a,**k:reply(),probe=False,checkpoint=p,cache_identity='model-a')
    assert out[3].speaker=='La Thiên' and s['cached_calls']==0


def test_bad_schema_not_cached(tmp_path):
    p=tmp_path/'db';_,s=runner(p,lambda *a,**k:{'bad':True});assert s['failed']
    _,s=runner(p,lambda *a,**k:reply());assert s['calls']==2 and s['cached_calls']==0


def test_empty_result_cached(tmp_path):
    p=tmp_path/'db';_,s=runner(p,lambda *a,**k:{'results':[]});assert s['calls']==1 and s['completed_groups']==1
    _,s=runner(p,lambda *a,**k:reply(),budget=0);assert s['cached_calls']==1 and s['completed_groups']==1


def test_project_isolation(tmp_path):
    assert checkpoint_path(tmp_path/'p.db','a')!=checkpoint_path(tmp_path/'p.db','b')
    assert checkpoint_path(tmp_path/'p.db','a')!=checkpoint_path(tmp_path/'q.db','a')
