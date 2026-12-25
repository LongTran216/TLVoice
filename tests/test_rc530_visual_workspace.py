from vnvoice.visual_speaker_workspace import review_intervals, review_visual_project
from vnvoice.speaker_workspace import speaker_stage


def test_windows():
    def row(a,b,locked=False): return dict(start_ms=a,end_ms=b,locked=locked)
    assert review_intervals({'rows':[row(0,2000),row(2000,4000),row(4100,4500),row(5000,7000,True),row(8000,11000),row(9000,10000)]}) == [(200,1800),(2200,3800)]


def test_stage():
    assert speaker_stage(review_visual_project)=='Kiểm chứng hình ảnh'


def test_stale_source(tmp_path):
    import pytest
    p=tmp_path/'video';p.write_bytes(b'x')
    with pytest.raises(ValueError,match='Nguồn đã thay đổi'):
        review_visual_project(p,(),{},None,None,None)


def test_cancel(tmp_path):
    import threading, pytest
    e=threading.Event();e.set()
    with pytest.raises(InterruptedError):
        review_visual_project(tmp_path,(),{},None,None,None,cancel=e)


def test_worker_fusion(tmp_path,monkeypatch):
    from contextlib import nullcontext
    from vnvoice.media_integrity import source_signature
    from vnvoice import visual_active_speaker, visual_speech_probe, resource_runtime
    from test_rc528_av_fusion import fixture
    p=tmp_path/'video';p.write_bytes(b'x'); sig=source_signature(p)
    a,v=fixture();a['source']=v['source']=list(sig)
    a['rows'][0]['locked']=False
    monkeypatch.setattr(resource_runtime,'model_scope',lambda **kw:nullcontext())
    monkeypatch.setattr(visual_active_speaker,'LightASDCPU',lambda *a:object())
    def run(source,model,intervals,**kw):
        assert intervals and kw['asd_limit']==24 and kw['limit']==1200
        # Match the centered window requested by the real worker.
        v['bursts'][0].update(start_ms=intervals[0][0],end_ms=intervals[0][1])
        for i, frame in enumerate(v['bursts'][0]['frames']):
            frame['actual_ms']=intervals[0][0]+i*40
        return v
    monkeypatch.setattr(visual_speech_probe,'run',run)
    out=review_visual_project(p,sig,a,None,None,None)
    assert out['results'][0]['status']=='experimental_association'
    assert out['coverage']=={'total_cues':len(a['rows']),'eligible_windows':1,'reviewed_windows':1}
