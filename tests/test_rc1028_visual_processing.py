import cv2
import numpy as np
import pytest
from vnvoice import removal_pro as pro
from vnvoice.balanced_subtitle_removal import SubtitleBoxTracker

ROI=(0,64,192,64)
BOX=(40,78,16,16)

def frame():
    f=np.full((128,192,3),50,np.uint8)
    f[78:94,40:56]=240
    return f

@pytest.mark.parametrize('threshold',[5.,13.])
def test_local_change_withholds_old_boxes(threshold):
    t=SubtitleBoxTracker(ROI,30,3,threshold=threshold)
    calls=[]
    def read(f):
        calls.append(1)
        return [BOX] if f[80,42,0]==240 else []
    assert t.update(frame(),0,read)==[BOX]
    blank=np.full((128,192,3),50,np.uint8)
    assert t.update(blank,1,read)==[]
    assert t.update(blank,2,read)==[]
    assert t.update(blank,3,read)==[]
    assert len(calls)==2 and t.withheld==2

@pytest.mark.parametrize('threshold',[5.,13.])
def test_local_change_detects_appearance(threshold):
    t=SubtitleBoxTracker(ROI,30,2,threshold=threshold)
    def read(f): return [BOX] if f[80,42,0]==240 else []
    assert not t.update(np.full((128,192,3),50,np.uint8),0,read)
    assert not t.update(frame(),1,read)
    assert t.update(frame(),2,read)==[BOX]
    assert t.calls==2


def test_pro_cache_native_parity_and_context(monkeypatch):
    monkeypatch.setattr(pro,'visual_boxes',lambda f,r: [])
    cache=pro.ProPatchCache()
    original=pro._repair_patch
    calls=[]
    def counted(*args):
        calls.append(1)
        return original(*args)
    monkeypatch.setattr(pro,'_repair_patch',counted)
    for i in range(8):
        f=frame(); f[0,0]=i
        expected,ok=pro.repair_checked(f,[BOX],ROI)
        actual,changed=pro.repair_checked(f.copy(),[BOX],ROI,inplace=True,patch_cache=cache)
        assert ok and changed and np.array_equal(actual,expected)
    assert cache.hits==7 and len(calls)==9
    f=frame(); f[73,38]=99 # context outside the OCR box
    pro.repair_checked(f,[BOX],ROI,patch_cache=cache)
    assert cache.hits==7 and len(calls)==10


def test_cache_padding_and_boxes_are_keys(monkeypatch):
    monkeypatch.setattr(pro,'visual_boxes',lambda f,r: [])
    c=pro.ProPatchCache()
    for b,p in [([BOX],5),([BOX],6),([(41,78,16,16)],6)]:
        pro.repair_checked(frame(),b,ROI,p,patch_cache=c)
    assert c.hits==0
    pro.repair_checked(frame(),[(41,78,16,16)],ROI,6,patch_cache=c)
    assert c.hits==1


def test_cache_budget_and_mutation_isolation():
    c=pro.ProPatchCache(max_bytes=1)
    for _ in range(2): assert c.get(frame(),[BOX],5) is not None
    assert c.entry is None and c.hits==0
    c=pro.ProPatchCache(); f=frame()
    region,p=c.get(f,[BOX],5); reference=p.copy(); p[:]=0
    _,q=c.get(f,[BOX],5); assert np.array_equal(q,reference)
    q[:]=255
    _,r=c.get(f,[BOX],5); assert np.array_equal(r,reference)
    assert c.hits==2


def test_no_cache_on_fallback(monkeypatch):
    monkeypatch.setattr(pro,'visual_boxes',lambda f,r: [])
    monkeypatch.setattr(pro,'_repair_patch',lambda *a: None)
    c=pro.ProPatchCache()
    expected,ok=pro.repair_checked(frame(),[BOX],ROI)
    result,changed=pro.repair_checked(frame(),[BOX],ROI,patch_cache=c)
    assert ok==changed and np.array_equal(result,expected) and c.entry is None
