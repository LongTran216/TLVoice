import cv2
import numpy as np
import pytest
from vnvoice import removal_pro as pro
from vnvoice.balanced_subtitle_removal import SubtitleBoxTracker, BalancedRepairCache, repair_balanced_frame

ROI=(0,64,192,64)
BOX=(40,78,24,16)

def frame(level=50):
    f=np.full((128,192,3),level,np.uint8)
    f[78:94,40:64]=240
    return f

def test_returning_ocr_roi_reuses_two_states():
    t=SubtitleBoxTracker(ROI,1,1,threshold=13)
    calls=[]
    def read(f):
        calls.append(int(f[70,0,0]))
        return [BOX] if calls[-1]==50 else []
    for i,level in enumerate([50,100,50,100,50]):
        assert t.update(frame(level),i,read)==([BOX] if level==50 else [])
    assert calls==[50,100] and t.hits==3

def test_return_before_refresh_recovers_exact_boxes_without_postponing_new_ocr():
    t=SubtitleBoxTracker(ROI,30,3,threshold=13)
    calls=[]
    def read(f): calls.append(int(f[70,0,0])); return [BOX]
    assert t.update(frame(50),0,read)==[BOX]
    assert t.update(frame(100),1,read)==[]
    assert t.update(frame(50),2,read)==[BOX]
    assert t.update(frame(100),3,read)==[BOX]
    assert calls==[50,100]

def test_equal_luminance_colour_change_withholds_old_boxes():
    a=np.full((128,192,3),29,np.uint8); b=a.copy()
    a[78:94,40:64]=(255,0,0); b[78:94,40:64]=(0,0,97)
    assert np.array_equal(cv2.cvtColor(a,cv2.COLOR_BGR2GRAY),cv2.cvtColor(b,cv2.COLOR_BGR2GRAY))
    t=SubtitleBoxTracker(ROI,30,3,threshold=13)
    assert t.update(a,0,lambda _: [BOX])==[BOX]
    assert t.update(b,1,lambda _: pytest.fail('too early'))==[]
    assert t.update(b,3,lambda _: [])==[]
    assert t.calls==2

def test_ocr_lru_budget_preserves_exactness():
    t=SubtitleBoxTracker(ROI,1,1,threshold=13,max_bytes=2*192*64*3)
    calls=[]
    for i,level in enumerate([50,100,50,150,50,100]):
        t.update(frame(level),i,lambda f: calls.append(int(f[70,0,0])) or [BOX])
    assert calls==[50,100,150,100]

def test_pro_recurrent_context_native_parity(monkeypatch):
    monkeypatch.setattr(pro,'visual_boxes',lambda *a: [])
    native=pro._repair_patch; calls=[]
    def counted(*args): calls.append(1); return native(*args)
    expected=[pro.repair_checked(frame(n),[BOX],ROI)[0] for n in (50,100)]
    monkeypatch.setattr(pro,'_repair_patch',counted)
    cache=pro.ProPatchCache()
    for i in range(10):
        f=frame((50,100)[i%2]); f[0,0]=i
        got,ok=pro.repair_checked(f,[BOX],ROI,patch_cache=cache)
        e=expected[i%2].copy(); e[0,0]=i
        assert ok and np.array_equal(got,e)
    assert len(calls)==2 and cache.hits==8

def test_balanced_recurrent_context_native_parity(monkeypatch):
    expected=[repair_balanced_frame(frame(n),[BOX]) for n in (50,100)]
    native=cv2.inpaint; calls=[]
    def counted(*a): calls.append(1); return native(*a)
    monkeypatch.setattr(cv2,'inpaint',counted)
    cache=BalancedRepairCache()
    for i in range(10):
        assert np.array_equal(repair_balanced_frame(frame((50,100)[i%2]),[BOX],cache=cache),expected[i%2])
    assert len(calls)==2

def test_balanced_cache_hit_mutation_isolated():
    cache=BalancedRepairCache(); crop=np.zeros((4,4,3),np.uint8)
    cache.apply(crop,(),lambda: crop+1)
    cache.apply(crop,(),lambda: pytest.fail('miss'))[:]=9
    assert np.all(cache.apply(crop,(),lambda: pytest.fail('miss'))==1)

def test_visual_candidate_recurrent_roi(monkeypatch):
    calls=[]
    monkeypatch.setattr(pro,'visual_boxes',lambda f,r: calls.append(1) or [BOX])
    cache=pro.VisualBoxCache()
    for i in range(5):
        f=frame((50,100)[i%2]); f[0,0]=i
        assert cache.get(f,ROI)==[BOX]
    assert len(calls)==2

def test_cache_limits_dtype_and_copy():
    from vnvoice.exact_visual_cache import ExactVisualCache
    cache=ExactVisualCache(20,max_entries=2)
    a=np.ones((2,2),np.uint8); b=a+1; c=a+2
    cache.put('k',a,('a',),extra_bytes=5)
    a[:]=9
    cache.put('k',b,('b',),extra_bytes=5)
    assert cache.get('k',np.ones((2,2),np.uint8))==('a',)
    cache.put('k',c,('c',),extra_bytes=5)
    assert cache.bytes_used==18 and cache.get('k',b) is None
    assert cache.get('other',c) is None
    assert cache.get('k',c.astype(np.int8)) is None
    cache.put('k',np.zeros((30,30),np.uint8),())
    assert cache.bytes_used==18
