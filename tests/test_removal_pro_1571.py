import cv2
import numpy as np
from vnvoice.removal_pro import repair_checked

def test_no_text():
    f=np.full((100,320,3),80,np.uint8)
    r,changed=repair_checked(f,[],(0,60,320,40))
    assert not changed and np.array_equal(f,r)

def test_visual_fallback():
    f=np.full((100,320,3),80,np.uint8)
    cv2.putText(f,'TEST WORD',(40,85),cv2.FONT_HERSHEY_SIMPLEX,.65,(0,0,0),4)
    cv2.putText(f,'TEST WORD',(40,85),cv2.FONT_HERSHEY_SIMPLEX,.65,(255,255,255),1)
    r,changed=repair_checked(f,[],(0,60,320,40))
    assert changed and np.array_equal(r[:50],f[:50])
    assert np.abs(r.astype(float)-80).mean()<np.abs(f.astype(float)-80).mean()
