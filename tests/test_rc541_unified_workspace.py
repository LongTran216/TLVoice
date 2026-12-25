from contextlib import contextmanager
from threading import Event
import copy
import pytest
from vnvoice import unified_av_workspace as w
from vnvoice.media_integrity import source_signature
from vnvoice.speaker_workspace import speaker_stage
from test_rc539_face_review import data,unit


def setup(tmp_path,monkeypatch,visible=True):
    source=tmp_path/'video.mp4'; source.write_bytes(b'video'); sig=source_signature(source)
    audio,visual=data(('A','A','B','B'))
    audio['source']=visual['source']=list(sig)
    for r in audio['rows']: r.update(locked=False,text='test')
    if not visible: visual['bursts']=[]
    events=[]; active=[]
    @contextmanager
    def scope(**kw):
        assert not active; active.append(1)
        try: yield
        finally: active.pop()
    monkeypatch.setattr(w,'model_scope',scope)
    monkeypatch.setattr(w,'valid_yunet',lambda p:True); monkeypatch.setattr(w,'valid_sface',lambda p:True)
    monkeypatch.setattr(w,'LightASDCPU',lambda *a:events.append('asd_load'))
    def scan(*a,**kw):
        assert active and kw['asd_limit']==24 and kw['limit']==1200
        events.append('scan'); return visual
    monkeypatch.setattr(w,'run',scan)
    def acoustic(*a,**kw):
        assert not active and kw['budget']==64
        events.append('audio'); return dict(results=[],reference_banks_complete=True,duplicate_pcm_groups=[],valid_reference_rows=[1,2,3,4])
    monkeypatch.setattr(w,'review_project_audio',acoustic)
    class Reader:
        def __init__(self,*a): assert active; events.append('face_load')
        def __call__(self,*a): return unit()
        def close(self): events.append('face_close')
    monkeypatch.setattr(w,'Reader',Reader)
    args=(source,sig,audio,[(1,'A'),(2,'A'),(3,'B'),(4,'B')],'yunet','repo','weights','sface')
    return args,events


def test_pipeline(tmp_path,monkeypatch):
    args,events=setup(tmp_path,monkeypatch); before=copy.deepcopy(args[2]); r=w.review_unified_project(*args)
    assert events==['asd_load','scan','audio','face_load','face_close']
    assert r['selected_windows']==4 and args[2]==before
    assert speaker_stage(w.review_unified_project)=='Đối chứng tổng hợp'


def test_no_face_skips_model(tmp_path,monkeypatch):
    args,events=setup(tmp_path,monkeypatch,False); r=w.review_unified_project(*args)
    assert events==['asd_load','scan','audio'] and not r['pairs']


def test_cancel(tmp_path,monkeypatch):
    args,events=setup(tmp_path,monkeypatch); cancel=Event(); cancel.set()
    with pytest.raises(InterruptedError): w.review_unified_project(*args,cancel=cancel)
    assert not events


def test_stale(tmp_path,monkeypatch):
    args,events=setup(tmp_path,monkeypatch); args[0].write_bytes(b'changed')
    with pytest.raises(ValueError): w.review_unified_project(*args)
    assert not events


def test_entries():
    r=dict(pairs=[dict(rows=[1,2],status='joint_split_candidate',labels=['A','B'],locked=True),dict(rows=[2,3],status='joint_consistency')],acoustic=dict(rows=[dict(row=3,status='label_conflict_review',previous_label='B',proposed_identity='A')]))
    assert [x[0] for x in w.review_entries(r)]==[(1,2),(3,)]
