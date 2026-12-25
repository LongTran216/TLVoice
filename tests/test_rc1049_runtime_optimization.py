import os
from types import SimpleNamespace
from pathlib import Path
import cv2
import numpy as np
import pytest
from vnvoice import resource_runtime as r, narration_content_cache as nc
from vnvoice import region_model_cache as w, rapid_model_cache as o
from vnvoice.motion_background import MotionBackground

@pytest.mark.parametrize('shape,region', [((100,150),(slice(0,10),slice(0,8))),((100,150),(slice(90,100),slice(142,150))),((100,150),(slice(24,60),slice(35,88))),((5,6),(slice(1,2),slice(1,3))),((100,150),(slice(0,100),slice(0,150)))])
def test_box_filter_exact(shape,region):
    mask=np.random.default_rng(43).random(shape)>.2
    old=cv2.boxFilter(mask.astype('float32'),-1,(25,25),normalize=False,borderType=cv2.BORDER_CONSTANT)[region]
    assert np.array_equal(MotionBackground._local_counts(mask,region),old)

def test_filter_limits_work(monkeypatch):
    calls=[]; original=cv2.boxFilter
    def counted(src,*a,**kw):
        calls.append(src.shape);return original(src,*a,**kw)
    monkeypatch.setattr(cv2,'boxFilter',counted)
    MotionBackground._local_counts(np.ones((1080,1920),bool),(slice(800,840),slice(720,920)))
    assert calls==[(64,224)]

@pytest.mark.parametrize('shift',[(0,0),(-10,0)])
def test_motion_early_conflict(monkeypatch,shift):
    rng=np.random.default_rng(12); frame=rng.integers(0,255,(200,360,3),dtype=np.uint8)
    mask=np.zeros(frame.shape[:2],np.uint8);calls=[]
    def match(*a,**kw):
        dx,dy=shift if not calls else (10,0)
        calls.append(1); score=np.ones((49,49),np.float32);score[24+dy,24+dx]=0;return score
    monkeypatch.setattr(cv2,'matchTemplate',match)
    assert MotionBackground()._translation(frame,frame,mask,mask) is None
    assert len(calls)==(1 if shift==(0,0) else 2)

def test_adapter_digest_memo_and_mutation(tmp_path,monkeypatch):
    from vnvoice import source_digest_memo as memo
    p=tmp_path/'engine.py';p.write_bytes(b'old')
    monkeypatch.setattr(nc,'__file__',str(tmp_path/'narration_content_cache.py'))
    original=nc.digest_file; calls=[]
    def digest(*a,**kw):calls.append(1);return original(*a,**kw)
    monkeypatch.setattr(nc,'digest_file',digest)
    first=nc._adapter_digest()
    assert nc._adapter_digest()==first and len(calls)==1
    stamp=p.stat();p.write_bytes(b'new');os.utime(p,ns=(stamp.st_atime_ns,stamp.st_mtime_ns))
    assert nc._adapter_digest()!=first and len(calls)==2
    monkeypatch.setattr(memo,'change_token',lambda _:None)
    nc._adapter_digest();nc._adapter_digest();assert len(calls)==4

@pytest.mark.parametrize('cache',[w,o])
def test_model_change_token_and_unknown(cache,tmp_path,monkeypatch):
    for name in ('model.bin','det.onnx','cls.onnx','rec.onnx'):(tmp_path/name).write_bytes(b'x')
    token=[1]; monkeypatch.setattr(cache,'windows_model_token',lambda _:token[0])
    factory=object(); ident=lambda: w._identity(factory,tmp_path,2) if cache is w else o.identity(tmp_path,2,factory)
    before=ident();assert before is not None and before==ident()
    token[0]=2;assert ident()!=before
    token[0]=None;assert ident() is None

@pytest.mark.parametrize('invalid',[True,'123',1.5,float('inf'),-1])
def test_memory_optional_bytes_strict(monkeypatch,invalid):
    import psutil
    monkeypatch.setattr(psutil,'virtual_memory',lambda:SimpleNamespace(available=1,total=invalid))
    monkeypatch.setattr(psutil,'Process',lambda:SimpleNamespace(memory_info=lambda:SimpleNamespace(rss=invalid)))
    assert r.memory_snapshot()=={'available':1,'total':None,'rss':None}

@pytest.mark.parametrize('cache',[w,o])
@pytest.mark.parametrize('unknown',[False,True])
def test_actual_model_lease_token(cache,unknown,tmp_path,monkeypatch):
    for name in ('model.bin','det.onnx','cls.onnx','rec.onnx'):(tmp_path/name).write_bytes(b'x')
    token=[None if unknown else 1]; monkeypatch.setattr(cache,'windows_model_token',lambda _:token[0])
    memory={'available':8*2**30,'total':16*2**30}
    monkeypatch.setattr(r,'memory_snapshot',lambda:memory);monkeypatch.setattr(cache,'memory_snapshot',lambda:memory)
    monkeypatch.setattr(r,'_profile','balanced')
    calls=[]
    def factory(*a,**kw):
        obj=object();calls.append(obj);return obj
    def acquire():return w.acquire(factory,tmp_path,2)[0] if cache is w else o.acquire(tmp_path,2,factory)
    with r.MODEL_LOCK:
        cache.release()
        try:
            first=acquire();second=acquire()
            assert (first is second) is not unknown
            if not unknown:token[0]=2
            assert acquire() is not second
            assert len(calls)==(3 if unknown else 2)
        finally:cache.release()

@pytest.mark.parametrize('cache',[w,o])
def test_model_changed_during_load(cache,tmp_path,monkeypatch):
    for name in ('model.bin','det.onnx','cls.onnx','rec.onnx'):(tmp_path/name).write_bytes(b'x')
    token=[1];monkeypatch.setattr(cache,'windows_model_token',lambda _:token[0])
    memory={'available':8*2**30,'total':16*2**30}
    monkeypatch.setattr(r,'memory_snapshot',lambda:memory);monkeypatch.setattr(cache,'memory_snapshot',lambda:memory)
    def factory(*a,**kw):token[0]+=1;return object()
    with r.MODEL_LOCK:
        cache.release()
        try:
            with pytest.raises(RuntimeError,match='thay đổi'):
                w.acquire(factory,tmp_path,2) if cache is w else o.acquire(tmp_path,2,factory)
            assert not cache.status()['cached']
        finally:cache.release()
