from vnvoice import recall_verifier as rv
from vnvoice.recognition_performance import LazyEngine
from test_rc121_coverage import pcm
from test_rc123_recall_verifier import Verifier
from test_rc513_actionable_recall import row


def report():
    return dict(independent_checked=0, independent_recovered=0, recovered=0,
                unresolved=[dict(start=0,end=1),dict(start=1,end=2)])


def test_cold_load_is_separate_from_decode(pcm, monkeypatch):
    ticks = iter([0., 10., 10., 11., 11., 12.])
    monkeypatch.setattr(rv, 'perf_counter', lambda: next(ticks))
    r = report()
    engine = LazyEngine(lambda: Verifier('你好'))
    out = rv.confirm_pending([], [(0,1,[[row(.1,.4)]]),(1,2,[])], pcm, engine, r, adaptive=True)
    assert len(out)==1
    assert r['independent_engine_loads']==1
    assert r['independent_engine_load_seconds']==10
    assert r['independent_decode_seconds']==2
    assert all(v['seconds']==1 for v in r['independent_adaptive_cost'].values())


def test_full_cache_never_loads_engine(pcm,tmp_path):
    pending=[(0,1,[[row(.1,.4)]])]
    rv.confirm_pending([], pending, pcm, LazyEngine(lambda:Verifier('你好')), report(), checkpoint=tmp_path, adaptive=True)
    def forbidden():
        raise AssertionError('cache hit loaded model')
    r=report()
    rv.confirm_pending([],pending,pcm,LazyEngine(forbidden),r,checkpoint=tmp_path,adaptive=True)
    assert r['independent_engine_loads']==0
    assert r['independent_decode_seconds']==0
    assert r['independent_recovered']==1
