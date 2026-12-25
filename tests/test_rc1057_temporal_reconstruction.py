import cv2
import numpy as np
import pytest
from vnvoice import removal_pro as pro
from vnvoice.motion_background import MotionBackground
from test_rc1047_motion_background import background, fixture, ROI, BOX

@pytest.fixture(autouse=True)
def known_boxes(monkeypatch):
    monkeypatch.setattr(pro,'visual_boxes',lambda *a: [])

@pytest.mark.parametrize('step',[-20,8,20,24])
def test_two_frame_donors_are_exact_and_only_fill_spatial_changes(step):
    base=background(); near=MotionBackground(history_depth=1); multi=MotionBackground()
    improvements=0
    for i in range(6):
        clean,frame=fixture(base,i*step)
        spatial,_=pro.repair_checked(frame,[BOX],ROI)
        one,_=pro.repair_checked(frame,[BOX],ROI,motion=near)
        two,_=pro.repair_checked(frame,[BOX],ROI,motion=multi)
        changed=np.any(two!=one,axis=2)
        assert np.array_equal(two[changed],clean[changed])
        assert np.all(np.any(spatial!=frame,axis=2)[changed])
        assert np.all(two[np.any(one!=spatial,axis=2)]==one[np.any(one!=spatial,axis=2)])
        improvements+=int(changed.sum())
    assert improvements==multi.older_pixels>0
    assert multi.retained_bytes<=multi.max_bytes

@pytest.mark.parametrize('mode',['cut','missing','stationary','roi','jump'])
def test_history_discontinuity(mode):
    base=background(); multi=MotionBackground()
    for i in range(2):
        _,frame=fixture(base,i*20); pro.repair_checked(frame,[BOX],ROI,motion=multi)
    assert multi.older is not None
    _,frame=fixture(background(88) if mode=='cut' else base,{'cut':40,'missing':40,'stationary':20,'roi':40,'jump':70}[mode])
    roi=(21,45,319,140) if mode=='roi' else ROI
    boxes=[] if mode=='missing' else [BOX]
    spatial,_=pro.repair_checked(frame,boxes,roi)
    out,_=pro.repair_checked(frame,boxes,roi,motion=multi)
    assert np.array_equal(spatial,out)
    assert multi.older is None and multi.older_shift is None
    assert multi.older_pixels==0


def test_shared_memory_budget_falls_back_to_one_frame():
    base=background(); near=MotionBackground(history_depth=1); multi=MotionBackground(max_bytes=360*200*4)
    for i in range(5):
        _,f=fixture(base,i*20)
        a,_=pro.repair_checked(f,[BOX],ROI,motion=near)
        b,_=pro.repair_checked(f,[BOX],ROI,motion=multi)
        assert np.array_equal(a,b)
        assert multi.retained_bytes<=multi.max_bytes
    assert multi.previous is not None and multi.older is None


def test_retained_sources_are_original_even_inplace():
    base=background(); multi=MotionBackground(); originals=[]
    for i in range(3):
        _,f=fixture(base,i*20); originals.append(f.copy())
        pro.repair_checked(f,[BOX],ROI,motion=multi,inplace=True)
    key,raw,mask=multi.older
    _,x0,y0,x1,y1,_,_=key
    assert np.array_equal(raw,originals[-2][y0:y1,x0:x1])
    assert not np.shares_memory(raw,f)
    multi.reset(); assert multi.retained_bytes==0


def test_older_direct_gate_rejects_cumulative_color_change():
    base=background(); near=MotionBackground(history_depth=1); multi=MotionBackground()
    for i in range(3):
        _,f=fixture(np.clip(base.astype('int16')+2*i,0,255).astype('uint8'),i*20)
        a,_=pro.repair_checked(f,[BOX],ROI,motion=near)
        b,_=pro.repair_checked(f,[BOX],ROI,motion=multi)
        assert np.array_equal(a,b)
    assert multi.older is not None and multi.older_pixels==0


def test_no_extra_template_search(monkeypatch):
    orig=cv2.matchTemplate; calls=[]
    def match(*a,**kw): calls.append(1);return orig(*a,**kw)
    monkeypatch.setattr(cv2,'matchTemplate',match)
    base=background(); counts=[]
    for depth in (1,2):
        calls.clear();m=MotionBackground(history_depth=depth)
        for i in range(6):
            _,f=fixture(base,i*20);pro.repair_checked(f,[BOX],ROI,motion=m)
        counts.append(len(calls))
    assert counts[0]==counts[1]>0 and m.older_pixels>0


def test_checkpoint_policy_only_invalidates_enabled_pro():
    from dataclasses import asdict
    from vnvoice.autonomous import Production,apply_removal_motion_identity
    for method,enabled,expected in [('pro',True,1057),('pro',False,1047),('balanced',True,None)]:
        cfg=Production('x','y',remove=True,removal_method=method,remove_motion_aware=enabled)
        data=asdict(cfg);apply_removal_motion_identity(cfg,data)
        assert data.get('removal_motion_policy')==expected
