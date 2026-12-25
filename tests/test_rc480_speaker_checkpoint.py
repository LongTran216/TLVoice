from test_rc479_speaker_context import fixture, call
from vnvoice.speaker_context_review import managed_review
from vnvoice import local_ai_runtime
import pytest


def test_restore_without_model(tmp_path, monkeypatch):
    p=tmp_path/'cache.sqlite'; r=fixture()
    monkeypatch.setattr(local_ai_runtime,'ROOT',tmp_path)
    monkeypatch.setattr(local_ai_runtime,'ready',lambda:False)
    for path in (local_ai_runtime.model_path(tmp_path),local_ai_runtime.executable(tmp_path)):
        path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(b'test')
    monkeypatch.setattr(local_ai_runtime,'start',lambda **k:'owned')
    monkeypatch.setattr(local_ai_runtime,'stop',lambda p:None)
    import vnvoice.speaker_context_review as mod
    monkeypatch.setattr(mod,'request_review',lambda *a:{'results':[{'row':1,'quote':'first','kind':'narration','reason':'check'}]})
    first=managed_review(r,checkpoint=p)
    monkeypatch.setattr(local_ai_runtime,'start',lambda **k:pytest.fail('unnecessary model launch'))
    second=managed_review(r,checkpoint=p,budget=0)
    assert first['calls']==1 and second['calls']==0 and second['restored_batches']==1
    assert first['suggestions']==second['suggestions']


def test_changed_context(tmp_path):
    p=tmp_path/'cache.sqlite'; r=fixture()
    call(r,lambda *a:{'results':[]},checkpoint=p)
    r['rows'][2]['text']='changed'
    assert call(r,lambda *a:pytest.fail('budget zero'),checkpoint=p,budget=0)['unreviewed']==1


def test_invalid_not_cached(tmp_path):
    p=tmp_path/'cache.sqlite'; r=fixture()
    assert call(r,lambda *a:{'results':[{'row':99}]},checkpoint=p)['invalid_batches']==1
    assert call(r,lambda *a:{'results':[]},checkpoint=p)['calls']==1


def test_namespace_isolation(tmp_path):
    p=tmp_path/'cache.sqlite'; r=fixture()
    call(r,lambda *a:{'results':[]},checkpoint=p,namespace='a')
    assert call(r,lambda *a:{'results':[]},checkpoint=p,namespace='b')['calls']==1


def test_cache_failure_does_not_stop(tmp_path):
    p=tmp_path/'cache.sqlite'; p.write_text('corrupt')
    out=call(fixture(),lambda *a:{'results':[]},checkpoint=p)
    assert out['reviewed']==1 and out['checkpoint_errors']>0
