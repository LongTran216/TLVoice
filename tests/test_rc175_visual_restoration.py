import numpy as np
import cv2
from vnvoice.balanced_subtitle_removal import repair_balanced_frame
from vnvoice.removal_pro import repair


def test_balanced_context_and_boundary():
    original=np.full((180,320,3),80,np.uint8)
    frame=original.copy(); frame[100:120,100:150]=255
    result=repair_balanced_frame(frame,[(100,100,50,20)])
    assert np.abs(result.astype(float)-original).mean()<.2
    assert np.array_equal(result[:90],original[:90])


def test_pro_local_mask(monkeypatch):
    frame=np.full((1080,1920,3),80,np.uint8)
    cv2.putText(frame,'TEST',(700,950),cv2.FONT_HERSHEY_SIMPLEX,1,(255,255,255),2)
    real=cv2.dilate; shapes=[]
    def tracked(mask,*args,**kwargs):
        shapes.append(mask.shape); return real(mask,*args,**kwargs)
    monkeypatch.setattr(cv2,'dilate',tracked)
    result=repair(frame,[(695,920,100,40)])
    assert shapes and shapes[0][0]*shapes[0][1]<frame.shape[0]*frame.shape[1]/20
    assert np.array_equal(result[:900],frame[:900])
    assert np.abs(result.astype(float)-80).mean()<np.abs(frame.astype(float)-80).mean()


def test_empty_and_outside():
    frame=np.zeros((30,40,3),np.uint8)
    assert np.array_equal(repair_balanced_frame(frame.copy(),[(100,100,4,4)]),frame)
    assert np.array_equal(repair(frame,[]),frame)
