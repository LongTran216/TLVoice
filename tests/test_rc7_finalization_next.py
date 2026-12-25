import threading
from pathlib import Path
import numpy as np
import pytest


def test_filtered_frames_share_cache(monkeypatch,tmp_path):
    from vnvoice import video_ocr as m
    src=tmp_path/'video';src.write_bytes(b'x')
    monkeypatch.setattr(m,'probe',lambda _: (100,100,1))
    monkeypatch.setattr(m,'outlined_text_image',lambda im: np.zeros_like(im))
    def frames(*a,**kw):
        for i in range(4): yield i,np.full((8,8),i,dtype=np.uint8)
    monkeypatch.setattr(m,'frames',frames)
    class Reader:
        calls=0
        def __call__(self,im):
            self.calls+=1;return '字幕',.95
        def batch(self,images,cancel=None):return [self(im) for im in images]
    r=Reader()
    out=m.extract_video_ocr(src,reader=r,outlined=True,language='chi_sim')
    assert r.calls==out['calls']==1 and out['samples']==4
    assert out['rows'][0]['end_ms']==1000


def test_roi_resume(monkeypatch,tmp_path):
    from vnvoice import roi_tracking as m,ocr_setup
    src=tmp_path/'source';src.write_bytes(b'x')
    exe=tmp_path/'tesseract';exe.touch()
    monkeypatch.setattr(m,'probe',lambda _: (160,100,2))
    monkeypatch.setattr(ocr_setup,'ready_runtime',lambda *a:(exe,None))
    def frames(*a,**kw):
        for i in range(4):yield i,np.full((60,100),i,dtype=np.uint8)
    monkeypatch.setattr(m,'frames',frames)
    calls=[]
    class Proc:
        returncode=0
        def __init__(self,*a,**kw): calls.append(1)
        def __enter__(self):return self
        def __exit__(self,*a):pass
        def communicate(self,**kw):return b'5\t1\t1\t1\t1\t1\t10\t20\t30\t10\t90\tword',b''
        def poll(self):return 0
    monkeypatch.setattr(m.subprocess,'Popen',Proc)
    stop=threading.Event()
    def progress(d,t,s):
        if d==2:stop.set()
    args=dict(start=0,end=2,search_roi=(10,10,100,60),step=.5,checkpoint_dir=tmp_path/'cp')
    with pytest.raises(InterruptedError):m.track_regions(src,**args,cancel=stop,progress=progress)
    assert len(calls)==2 and len(list((tmp_path/'cp').glob('*.json')))==1
    out=m.track_regions(src,**args)
    assert out['resumed']==2 and out['sampled']==4 and len(calls)==4
    assert out['rows'][0][4:]==(0,2) and not list((tmp_path/'cp').glob('*.json'))


def test_batch_existing_entry_not_evicted():
    from vnvoice.video_ocr import ExactFrameCache
    class Reader:
        def __call__(self,im):return int(im[0])
        def batch(self,images,cancel=None):return [self(im) for im in images]
    cache=ExactFrameCache(Reader(),capacity=3)
    a,b,c,d=[np.array([i]) for i in range(4)]
    for im in (a,b,c):cache(im)
    cache.prefetch([a,d]); assert cache(a)==0 and cache(d)==3 and cache.calls==4
