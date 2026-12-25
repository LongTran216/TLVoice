import ast
from concurrent.futures import Future, ThreadPoolExecutor
from pathlib import Path
from threading import Event, Barrier
from types import SimpleNamespace as NS
from unittest.mock import Mock
from vnvoice import timeline_media as tm


def test_pan_cancels_obsolete_work_before_debounce():
    source=Path(__file__).parents[1]/'src/vnvoice/pro_timeline.py'
    cls=next(n for n in ast.parse(source.read_text()).body if isinstance(n,ast.ClassDef) and n.name=='ProTimeline')
    scope={}
    names={'pan','_invalidate_detail','_cancel_preview'}
    exec(compile(ast.Module(body=[n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name in names],type_ignores=[]),str(source),'exec'),scope)
    slots=('_detail_future','_voice_detail_future','_future')
    c=NS(canvas=NS(offset=0,update=Mock()),_detail_timer=Mock(),_tokens={s:Event() for s in slots},_detail_key=('old',),_voice_detail_key=('old',),_detail_running_key=('old',))
    for name in names: setattr(c,name,scope[name].__get__(c))
    for s in slots: setattr(c,s,Future())
    tokens=c._tokens.copy(); futures=[getattr(c,s) for s in slots]
    futures[0].set_running_or_notify_cancel()
    c.pan(0)
    c._detail_timer.start.assert_not_called()
    c.pan(500)
    assert all(tokens[s].is_set() for s in slots[:2])
    assert not tokens[slots[2]].is_set()
    assert c._detail_future is None and c._voice_detail_future is None
    assert c._detail_key is None and c._voice_detail_key is None and c._detail_running_key is None
    assert futures[1].cancelled() and c._future is futures[2]
    c._detail_timer.start.assert_called_once()
    futures[0].set_result('obsolete')
    assert c._detail_future is None


def test_overview_singleflight_and_memory_reuse(tmp_path,monkeypatch):
    p=tmp_path/'media'; p.touch(); calls=[]; gate=Barrier(6)
    monkeypatch.setenv('VNVOICE_DISABLE_PREVIEW_CACHE','1')
    monkeypatch.setattr(tm,'_run',lambda args: calls.append(args) or b'\xff\xd8frame')
    tm.overview_thumbnails.cache_clear()
    def get(_):
        gate.wait(timeout=5)
        return tm.overview_thumbnails(str(p),1,8000)
    try:
        with ThreadPoolExecutor(max_workers=6) as pool: results=list(pool.map(get,range(6)))
        assert len(calls)==8 and all(len(r)==8 for r in results)
        results[0].clear()
        assert len(tm.overview_thumbnails(str(p),1,8000))==8 and len(calls)==8
        p.write_bytes(b'changed')
        assert len(tm.overview_thumbnails(str(p),1,8000))==8 and len(calls)==16
    finally: tm.overview_thumbnails.cache_clear()


def test_partial_overview_retries(tmp_path,monkeypatch):
    p=tmp_path/'media'; p.touch(); calls=[]
    monkeypatch.setenv('VNVOICE_DISABLE_PREVIEW_CACHE','1')
    def run(args):
        calls.append(args)
        if len(calls)==1: raise OSError('temporary')
        return b'\xff\xd8frame'
    monkeypatch.setattr(tm,'_run',run)
    tm.overview_thumbnails.cache_clear()
    try:
        assert len(tm.overview_thumbnails(str(p),1,8000))==7
        assert len(tm.overview_thumbnails(str(p),1,8000))==8
        assert len(tm.overview_thumbnails(str(p),1,8000))==8 and len(calls)==9
    finally: tm.overview_thumbnails.cache_clear()
