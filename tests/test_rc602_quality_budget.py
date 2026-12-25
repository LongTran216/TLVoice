from contextlib import nullcontext
import pytest
from vnvoice.speech_verification import retry_reviewed_chunks, select_quality_retries


def test_priority_and_limit():
    rows = [dict(cer=i/100, review=True) for i in range(100)]
    assert select_quality_retries(rows) == list(range(80,100))
    assert sum(r.get('retry') == 'limit' for r in rows) == 80
    assert all(r['review'] for r in rows)


def test_ties_stable_and_clean_excluded():
    rows = [dict(cer=.5, review=True) for _ in range(25)]
    rows[0]['review'] = False
    assert select_quality_retries(rows) == list(range(1,21))
    assert 'retry' not in rows[0]


def test_retry_actual_call_budget(tmp_path, monkeypatch):
    monkeypatch.setattr('vnvoice.resource_runtime.model_scope', lambda **kw: nullcontext())
    paths = [tmp_path/f'{i}.wav' for i in range(100)]
    for p in paths: p.write_bytes(b'old')
    calls=[]
    texts=[str(i) for i in range(100)]
    report=dict(model='m',chunks=[dict(chunk=i+1,cer=(i+1)/100,review=True) for i in range(100)])
    def synth(t,p): calls.append(t); p.write_bytes(b'new')
    def review(t,p,**kw): return dict(model='m',chunks=[dict(chunk=i+1,cer=0,observed=x,review=False) for i,x in enumerate(t)])
    result=retry_reviewed_chunks(texts,paths,report,synthesize=synth,acceptable=lambda p:True,reviewer=review)
    assert calls==texts[80:]
    assert all(p.read_bytes()==b'old' for p in paths[:80])
    assert all(p.read_bytes()==b'new' for p in paths[80:])
    assert sum(r.get('retry')=='limit' for r in result['chunks'])==80


def test_clean_no_model_scope(monkeypatch):
    monkeypatch.setattr('vnvoice.resource_runtime.model_scope',lambda **kw: pytest.fail('unnecessary scope'))
    r=dict(model='m',chunks=[dict(chunk=1,cer=0,review=False)])
    assert retry_reviewed_chunks(['a'],['a.wav'],r,synthesize=None,acceptable=None)==r


def test_invalid_second_report_never_commits(tmp_path, monkeypatch):
    monkeypatch.setattr('vnvoice.resource_runtime.model_scope', lambda **kw: nullcontext())
    paths=[tmp_path/'a.wav',tmp_path/'b.wav']
    for p in paths:p.write_bytes(b'old')
    r=dict(model='m',chunks=[dict(chunk=i+1,cer=.5,review=True) for i in range(2)])
    def review(*a,**kw):return dict(model='m',chunks=[dict(chunk=1,cer=0,observed='a'),dict(chunk=1,cer=0,observed='b')])
    with pytest.raises(RuntimeError):retry_reviewed_chunks(['a','b'],paths,r,synthesize=lambda t,p:p.write_bytes(b'new'),acceptable=lambda p:True,reviewer=review)
    assert all(p.read_bytes()==b'old' for p in paths)
    assert not list(tmp_path.glob('tts-retry-*'))
