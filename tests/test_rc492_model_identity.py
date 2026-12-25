from vnvoice import local_ai_runtime as rt
from vnvoice import subtitle_context_review as sub
from vnvoice.video_tools import Cue
import pytest


def setup(tmp_path, monkeypatch):
    monkeypatch.setattr(rt,'ROOT',tmp_path)
    monkeypatch.setattr(rt,'ready',lambda:False)
    for p in (rt.model_path(tmp_path),rt.executable(tmp_path)):
        p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b'test')
    monkeypatch.setattr(rt,'start',lambda **kw:'owned')
    monkeypatch.setattr(rt,'stop',lambda p:None)
    monkeypatch.setattr(sub,'request_review',lambda *a:{'results':[]})
    return [Cue(i*1000,(i+1)*1000,'hello') for i in range(3)]


def test_actual_model_change_invalidates(tmp_path,monkeypatch):
    cues=setup(tmp_path,monkeypatch); p=tmp_path/'checkpoint'
    assert sub.managed_review(cues,checkpoint=p)['calls']==1
    assert sub.managed_review(cues,checkpoint=p,budget=0)['restored_batches']==1
    rt.model_path(tmp_path).write_bytes(b'new model')
    assert sub.managed_review(cues,checkpoint=p,budget=0)['restored_batches']==0


def test_external_bypasses(tmp_path,monkeypatch):
    cues=setup(tmp_path,monkeypatch); p=tmp_path/'checkpoint'
    sub.managed_review(cues,checkpoint=p)
    monkeypatch.setattr(rt,'ready',lambda:True)
    monkeypatch.setattr(rt,'start',lambda **kw:None)
    result=sub.managed_review(cues,checkpoint=p)
    assert result['calls']==1 and result['restored_batches']==0 and result['checkpoint_unverified_service']


def test_borrowed_race_not_cached(tmp_path,monkeypatch):
    cues=setup(tmp_path,monkeypatch); p=tmp_path/'checkpoint'
    monkeypatch.setattr(rt,'start',lambda **kw:None)
    result=sub.managed_review(cues,checkpoint=p)
    assert result['failed'] and result['reviewed']==0
    assert sub.managed_review(cues,checkpoint=p,budget=0)['restored_batches']==0


def test_runtime_dll_change(tmp_path,monkeypatch):
    setup(tmp_path,monkeypatch); p=rt.executable(tmp_path).parent/'test.dll';p.write_bytes(b'a')
    a=rt.CheckpointIdentity(tmp_path);p.write_bytes(b'b')
    with pytest.raises(RuntimeError): a.check()
    assert a.key!=rt.CheckpointIdentity(tmp_path).key
