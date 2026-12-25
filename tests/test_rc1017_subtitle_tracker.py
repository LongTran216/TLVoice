import numpy as np
import pytest
from vnvoice.balanced_subtitle_removal import SubtitleBoxTracker

ROI=(0,8,32,16)
BOX=(2,10,10,6)
def frame(level=40): return np.full((24,32,3),level,np.uint8)

def test_identical_roi_reuses_even_when_outside_changes():
    tracker=SubtitleBoxTracker(ROI,2,1,threshold=13)
    calls=[]
    for i in range(9):
        f=frame(); f[0,0]=i
        assert tracker.update(f,i,lambda f:calls.append(1) or [BOX])==[BOX]
    assert (len(calls),tracker.hits)==(1,4)

def test_pending_scene_change_does_not_use_stale_boxes():
    t=SubtitleBoxTracker(ROI,20,3,threshold=13)
    calls=[]
    def read(f): calls.append(int(f[9,0,0])); return [BOX] if calls[-1]==40 else []
    assert t.update(frame(),0,read)==[BOX]
    assert t.update(frame(180),1,read)==[]
    assert t.update(frame(180),2,read)==[]
    assert t.update(frame(180),3,read)==[]
    assert calls==[40,180] and t.withheld==2

def test_gradual_change_compares_ocr_anchor():
    t=SubtitleBoxTracker(ROI,20,3,threshold=13)
    calls=[]
    for i in range(5): t.update(frame(40+5*i),i,lambda f:calls.append(int(f[9,0,0])) or [BOX])
    assert calls==[40,55]

def test_one_pixel_invalidates_at_periodic_refresh():
    t=SubtitleBoxTracker(ROI,1,1,threshold=13)
    f=frame(); t.update(f,0,lambda _: [BOX]); f[10,5,1]+=1
    assert t.update(f,1,lambda _: [])==[] and t.calls==2

def test_empty_evidence_reuse_and_return_copy():
    t=SubtitleBoxTracker(ROI,1,1,threshold=13)
    assert t.update(frame(),0,lambda _: [])==[]
    assert t.update(frame(),1,lambda _: pytest.fail('redundant OCR'))==[]
    assert t.calls==1 and t.hits==1
    t=SubtitleBoxTracker(ROI,1,1,threshold=13)
    result=t.update(frame(),0,lambda _: [BOX]); result.clear()
    assert t.update(frame(),1,lambda _: pytest.fail('redundant OCR'))==[BOX]

def test_budget_bypass_and_snapshot_before_repair():
    t=SubtitleBoxTracker(ROI,1,1,threshold=13,max_bytes=1)
    for i in range(2): t.update(frame(),i,lambda _: [BOX])
    assert t.calls==2 and t.entry is None
    t=SubtitleBoxTracker(ROI,1,1,threshold=13)
    f=frame(); t.update(f,0,lambda _: [BOX]); f[10,0]=200
    assert t.update(frame(),1,lambda _: pytest.fail('snapshot mutated'))==[BOX]

def test_no_reuse_if_ocr_raises():
    t=SubtitleBoxTracker(ROI,1,1,threshold=13)
    def bad(_): raise RuntimeError('OCR failed')
    with pytest.raises(RuntimeError): t.update(frame(),0,bad)
    assert t.update(frame(),1,lambda _: [BOX])==[BOX] and t.calls==1
