from vnvoice.visual_review_cache import key,save,load
from vnvoice.visual_speaker_workspace import review_visual_project
from vnvoice.media_integrity import source_signature
from test_rc528_av_fusion import fixture


def inputs(tmp_path):
    p=tmp_path/'video';p.write_bytes(b'video'); sig=source_signature(p)
    m=tmp_path/'face.onnx';m.write_bytes(b'model')
    w=tmp_path/'asd.model';w.write_bytes(b'weights')
    d=tmp_path/'model';d.mkdir();(d/'Model.py').write_text('pass')
    a,v=fixture();a['source']=v['source']=list(sig);a['rows'][0]['locked']=False
    return p,sig,a,v,m,tmp_path,w


def test_key_invalidates(tmp_path):
    p,sig,a,v,m,r,w=inputs(tmp_path)
    def k(): return key(sig,a,[(0,1600)],m,r,w)
    first=k(); w.write_bytes(b'new'); assert k()!=first
    second=k(); (r/'model'/'Model.py').write_text('new'); assert k()!=second
    third=k(); a['rows'][0]['locked']=True; assert k()!=third


def test_no_images_and_corruption(tmp_path):
    path=tmp_path/'cache'; assert save(path,'key',dict(schema=1,results=[],previews={'A':b'jpeg'}))
    assert load(path,'key')==dict(schema=1,results=[])
    assert load(path,'other') is None
    path.write_text(path.read_text().replace('results','changed')); assert load(path,'key') is None


def test_reuse_skips_models(tmp_path,monkeypatch):
    from contextlib import nullcontext
    from vnvoice import visual_active_speaker,visual_speech_probe,resource_runtime
    p,sig,a,v,m,r,w=inputs(tmp_path); path=tmp_path/'cache'
    monkeypatch.setattr(resource_runtime,'model_scope',lambda **kw:nullcontext())
    calls=[]
    monkeypatch.setattr(visual_active_speaker,'LightASDCPU',lambda *args:calls.append(1) or object())
    def scan(*args,**kw):
        v['bursts'][0]['start_ms'],v['bursts'][0]['end_ms']=args[2][0]
        for j,f in enumerate(v['bursts'][0]['frames']): f['actual_ms']=args[2][0][0]+j*40
        return v
    monkeypatch.setattr(visual_speech_probe,'run',scan)
    first=review_visual_project(p,sig,a,m,r,w,cache_path=path)
    second=review_visual_project(p,sig,a,m,r,w,cache_path=path)
    assert first['cache_status']=='saved' and second['cache_status']=='hit' and calls==[1]
    assert first['results']==second['results']
    w.write_bytes(b'new')
    assert review_visual_project(p,sig,a,m,r,w,cache_path=path)['cache_status']=='saved' and calls==[1,1]


def test_bounded_cache(tmp_path):
    from vnvoice.visual_review_cache import LIMIT
    path=tmp_path/'cache'
    assert save(path,'old',dict(schema=1,results=[]))
    assert not save(path,'new',dict(schema=1,results=['x'*LIMIT]))
    assert load(path,'old') is not None
    path.write_bytes(b'x'*(LIMIT+1)); assert load(path,'old') is None


def test_cancel_key(tmp_path):
    import threading,pytest
    p,sig,a,v,m,r,w=inputs(tmp_path); e=threading.Event(); e.set()
    with pytest.raises(InterruptedError): key(sig,a,[],m,r,w,e)
