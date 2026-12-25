from vnvoice import unified_av_workspace as w
from test_rc542_session_evidence import prepared


def test_face_cache_and_anchor_change(tmp_path, monkeypatch):
    args, events, _ = prepared(tmp_path, monkeypatch)
    cache = w.SessionEvidence()
    assert not w.review_unified_project(*args,evidence=cache)['face_reused']
    events.clear()
    assert w.review_unified_project(*args,evidence=cache)['face_reused']
    assert events == ['audio']
    args[2]['rows'][0]['label']='C'
    assert not w.review_unified_project(*args,evidence=cache)['face_reused']
    assert 'face_load' in events


def test_audio_only_without_visual_models(tmp_path, monkeypatch):
    args,events,_=prepared(tmp_path,monkeypatch)
    for row in args[2]['rows']: row['end_ms']=row['start_ms']+1200
    monkeypatch.setattr(w,'valid_yunet',lambda p:False)
    monkeypatch.setattr(w,'valid_sface',lambda p:False)
    r=w.review_unified_project(*args)
    assert r['audio_only'] and not r['pairs'] and events==['audio']


def test_face_slot_bound_and_clear():
    cache=w.SessionEvidence();cache.LIMIT=40
    assert cache.put('a',{'x':1})
    assert cache.put_face('b',{'y':2})
    assert not cache.put_face('c',{'y':'x'*100})
    assert cache.get_face('b')=={'y':2}
    cache.put('d',{'x':2}); assert cache.get_face('b') is None
    cache.put_face('e',{'y':3}); cache.clear(); assert cache.get_face('e') is None
