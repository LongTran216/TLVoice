import numpy as np
import cv2
from vnvoice.removal_pro import repair_checked


def test_owned_frame_matches_preview():
    rng=np.random.default_rng(190)
    frame=rng.integers(65,100,(720,1280,3),dtype=np.uint8)
    cv2.putText(frame,'TEST WORD',(300,650),cv2.FONT_HERSHEY_SIMPLEX,1,(255,255,255),2)
    original=frame.copy()
    boxes=[(290,615,240,45)]
    preview,changed=repair_checked(frame,boxes,(0,580,1280,140))
    owned=frame.copy()
    output,changed2=repair_checked(owned,boxes,(0,580,1280,140),inplace=True)
    assert changed and changed2 and output is owned
    assert np.array_equal(preview,output)
    assert np.array_equal(frame,original)
    assert np.array_equal(output[:580],original[:580])


def test_empty_owned_frame_no_copy():
    frame=np.full((1080,1920,3),80,np.uint8)
    out,changed=repair_checked(frame,[],(0,900,1920,180),inplace=True)
    assert out is frame and not changed
    preview,changed=repair_checked(frame,[],(0,900,1920,180))
    assert preview is not frame and not changed


def test_unchanged_fallback_preserved(monkeypatch):
    from vnvoice import removal_pro as mod
    frame=np.full((120,240,3),80,np.uint8)
    monkeypatch.setattr(mod,'_repair_patch',lambda *a: None)
    box=[(20,80,50,20)]
    a,ca=repair_checked(frame,box,(0,60,240,60))
    b,cb=repair_checked(frame.copy(),box,(0,60,240,60),inplace=True)
    assert ca==cb and np.array_equal(a,b)
