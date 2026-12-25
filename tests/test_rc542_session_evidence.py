import pytest
from vnvoice import unified_av_workspace as w
from test_rc541_unified_workspace import setup


def prepared(tmp_path, monkeypatch):
    args, events = setup(tmp_path, monkeypatch)
    for row in args[2]['rows']: row['end_ms'] = row['start_ms'] + 1600
    state = ['model-v1']
    monkeypatch.setattr(w, 'runtime_key', lambda *a: state[0])
    return args, events, state


def test_reuse_and_recompute(tmp_path, monkeypatch):
    args, events, state = prepared(tmp_path, monkeypatch)
    cache = w.SessionEvidence()
    assert not w.review_unified_project(*args, evidence=cache)['visual_reused']
    events.clear()
    args[2]['rows'][0]['text'] = 'corrected'
    assert w.review_unified_project(*args, evidence=cache)['visual_reused']
    assert events == ['audio']
    state[0] = 'model-v2'
    assert not w.review_unified_project(*args, evidence=cache)['visual_reused']
    assert events.count('scan') == 1


def test_changed_plan(tmp_path, monkeypatch):
    args, events, _ = prepared(tmp_path, monkeypatch)
    cache = w.SessionEvidence()
    w.review_unified_project(*args, evidence=cache)
    args[2]['rows'][0]['end_ms'] += 400
    assert not w.review_unified_project(*args, evidence=cache)['visual_reused']
    assert events.count('scan') == 2


def test_cache_bound_isolation_and_clear():
    cache = w.SessionEvidence(); cache.LIMIT = 50
    assert cache.put('a', {'data':[1,2]})
    cache.get('a')['data'].append(3)
    assert cache.get('a') == {'data':[1,2]}
    assert not cache.put('b', {'data':'x'*100})
    assert cache.get('b') is None
    cache.clear(); assert cache.get('a') is None


def test_incomplete_scan_not_cached(tmp_path, monkeypatch):
    args, events, _ = prepared(tmp_path, monkeypatch)
    args[2]['rows'][0]['end_ms'] += 400
    cache = w.SessionEvidence()
    w.review_unified_project(*args, evidence=cache)
    assert cache.raw is None


def test_no_opt_in(tmp_path, monkeypatch):
    args, events, _ = prepared(tmp_path, monkeypatch)
    monkeypatch.setattr(w,'runtime_key',lambda *a: pytest.fail('must not hash'))
    assert not w.review_unified_project(*args)['visual_reused']
