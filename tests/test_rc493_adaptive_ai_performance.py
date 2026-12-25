from threading import Event
from unittest.mock import Mock
import pytest
from vnvoice import local_ai_runtime as rt, subtitle_context_review as sub, speaker_context_review as speaker, config
from vnvoice.speaker_quality_cache import QualityCache
from vnvoice.video_tools import Cue


def test_quality_disk_opt_in(tmp_path, monkeypatch):
    monkeypatch.setattr(config,'DATA_DIR',tmp_path)
    monkeypatch.delenv('VNVOICE_ENABLE_PCM_QUALITY_CACHE',raising=False)
    monkeypatch.delenv('VNVOICE_DISABLE_SPEAKER_CACHE',raising=False)
    assert QualityCache.default().path is None
    monkeypatch.setenv('VNVOICE_ENABLE_PCM_QUALITY_CACHE','1')
    assert QualityCache.default().path == tmp_path/'speaker_quality.sqlite3'
    monkeypatch.setenv('VNVOICE_DISABLE_SPEAKER_CACHE','1')
    assert QualityCache.default().path is None


def test_no_subtitle_candidates_no_hash(tmp_path,monkeypatch):
    monkeypatch.setattr(rt,'prepare_checkpoint',Mock(side_effect=AssertionError('unnecessary hash')))
    monkeypatch.setattr(rt,'start',Mock(side_effect=AssertionError('unnecessary start')))
    out=sub.managed_review([Cue(0,3000,'Xin chào bạn.')],language='vi',checkpoint=tmp_path/'checkpoint')
    assert out['eligible']==out['calls']==0 and out['local_ai_resource']['identity_seconds']==0


def test_no_speaker_candidates_no_hash(tmp_path,monkeypatch):
    monkeypatch.setattr(rt,'prepare_checkpoint',Mock(side_effect=AssertionError('unnecessary hash')))
    monkeypatch.setattr(rt,'start',Mock(side_effect=AssertionError('unnecessary start')))
    row=dict(row=1,locked=True,group='unknown',text='hello',label='',start_ms=0,end_ms=3000)
    out=speaker.managed_review({'rows':[row]},checkpoint=tmp_path/'checkpoint')
    assert out['eligible']==out['calls']==0 and out['local_ai_resource']['identity_seconds']==0


def test_cancel_active_owned_request(monkeypatch):
    cancel=Event(); stopped=Event(); proc=object()
    monkeypatch.setattr(rt,'stop',lambda p: stopped.set() if p is proc else None)
    with rt.ManagedSession(cancel) as session:
        session.started=True; session.proc=proc
        def request():
            cancel.set()
            assert stopped.wait(2)
            raise OSError('connection closed')
        with pytest.raises(InterruptedError):session.request(request)
    assert stopped.is_set()


def test_borrowed_request_not_stopped(monkeypatch):
    cancel=Event(); stop=Mock();monkeypatch.setattr(rt,'stop',stop)
    with rt.ManagedSession(cancel) as session:
        session.started=True; session.proc=None
        def request():
            cancel.set(); return {'results':[]}
        with pytest.raises(InterruptedError):session.request(request)
    assert all(call.args==(None,) for call in stop.call_args_list)


def test_story_uses_full_artifact_identity(tmp_path,monkeypatch):
    from vnvoice import story_scene_ai
    from contextlib import contextmanager
    from vnvoice import resource_runtime
    @contextmanager
    def scope(**kw):yield
    monkeypatch.setattr(resource_runtime,'model_scope',scope)
    monkeypatch.setattr(rt,'ROOT',tmp_path)
    for p in (rt.model_path(tmp_path),rt.executable(tmp_path)):
        p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b'model')
    dll=rt.executable(tmp_path).parent/'test.dll';dll.write_bytes(b'old')
    monkeypatch.setattr(rt,'start',lambda **kw:'owned')
    monkeypatch.setattr(rt,'stop',lambda p:None)
    from test_rc466_scene_ai import fixture, reply
    monkeypatch.setattr(rt,'ready',lambda:False)
    request=Mock(side_effect=lambda *a,**kw:reply())
    monkeypatch.setattr(story_scene_ai,'request_scene',request)
    source,rows=fixture()
    _, first=rt.managed_review(source,rows,checkpoint=tmp_path/'checkpoint')
    assert first['calls']==2
    _, second=rt.managed_review(source,rows,checkpoint=tmp_path/'checkpoint')
    assert second['cached_calls']==2 and second['calls']==0
    dll.write_bytes(b'new dll')
    _, third=rt.managed_review(source,rows,checkpoint=tmp_path/'checkpoint')
    assert third['cached_calls']==0 and third['calls']==2
