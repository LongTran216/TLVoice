from threading import Event
import pytest
from vnvoice.video_tools import Cue
from vnvoice.subtitle_context_review import review, managed_review, candidate_rows
from vnvoice.subtitle_review_checkpoint import Checkpoint

ENDPOINT='http://127.0.0.1:8080/v1/chat/completions'

def cues(): return [Cue(i*1000,(i+1)*1000,'hello') for i in range(5)]
def run(path, request, rows=None, **kw):
    return review(rows or cues(), endpoint=ENDPOINT, model='test', request=request, checkpoint=path, batch_size=1, **kw)
def empty(*args): return {'results': []}
def never(*args): pytest.fail('Unexpected inference')

def test_resume_partial_and_budget(tmp_path):
    p=tmp_path/'db'
    first=run(p,empty,budget=2)
    assert (first['calls'],first['reviewed'])==(2,2)
    second=run(p,empty,budget=1)
    assert (second['calls'],second['restored_batches'],second['reviewed'])==(1,2,3)
    third=run(p,never,budget=0)
    assert (third['calls'],third['restored_batches'],third['unreviewed'])==(0,3,1)

def test_changed_context_and_namespace(tmp_path):
    p=tmp_path/'db'; run(p,empty,budget=4)
    rows=cues(); rows[0]=Cue(0,1000,'different')
    assert run(p,empty,rows,budget=4)['restored_batches']<4
    assert run(p,empty,budget=4,namespace='other')['restored_batches']==0

def test_invalid_response_not_cached(tmp_path):
    p=tmp_path/'db'
    report=run(p,lambda *a:{'results':[{'id':99}]},budget=1)
    assert report['invalid_batches']==1
    assert run(p,empty,budget=1)['restored_batches']==0

def test_failure_not_cached_and_prior_preserved(tmp_path):
    p=tmp_path/'db'; run(p,empty,budget=1)
    report=run(p,lambda *a:None,budget=4)
    assert report['failed'] and report['restored_batches']==1
    assert run(p,empty,budget=3)['reviewed']==4

def test_corrupt_db_fallback(tmp_path):
    p=tmp_path/'db'; p.write_text('not sqlite')
    report=run(p,empty,budget=4)
    assert report['checkpoint_errors']>0 and report['reviewed']==4

def test_cancel_keeps_completed_batches(tmp_path):
    p=tmp_path/'db'; event=Event(); calls=[]
    def req(*a):
        calls.append(1)
        if len(calls)==2: event.set()
        return empty()
    with pytest.raises(InterruptedError): run(p,req,budget=4,cancel=event)
    assert run(p,never,budget=0)['restored_batches']==1

def test_managed_cache_only_skips_runtime(tmp_path,monkeypatch):
    import vnvoice.subtitle_context_review as mod
    from vnvoice import local_ai_runtime as rt
    p=tmp_path/'db'; started=[]; stopped=[]
    monkeypatch.setattr(rt,'ROOT',tmp_path)
    monkeypatch.setattr(rt,'ready',lambda:False)
    for path in (rt.model_path(tmp_path),rt.executable(tmp_path)):
        path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(b'test')
    monkeypatch.setattr(rt,'start',lambda **kw:started.append(1) or 'proc')
    monkeypatch.setattr(rt,'stop',lambda proc:stopped.append(proc))
    monkeypatch.setattr(mod,'request_review',empty)
    assert managed_review(cues(),checkpoint=p)['calls']==1
    monkeypatch.setattr(rt,'start',lambda **kw:pytest.fail('Unexpected startup'))
    assert managed_review(cues(),checkpoint=p)['restored_batches']==1
    assert started==[1] and stopped==['proc']

def test_rank_linguistic_before_length():
    assert candidate_rows([(1,'warning','Câu dài'),(2,'warning','kana'),(3,'info','Nội dung trùng phụ đề liền trước')])==[2,3,1]

def test_cached_suggestions_revalidated_with_current_times(tmp_path):
    p=tmp_path/'db'
    run(p,lambda *a:{'results':[{'id':2,'quote':'hello','replacement':'hi','reason':'test'}]},budget=1)
    rows=cues(); rows[1]=Cue(1100,2100,'hello')
    r=run(p,never,rows,budget=0)
    assert r['suggestions'][0]['start_ms']==1100
    assert r['suggestions'][0]['end_ms']==2100
