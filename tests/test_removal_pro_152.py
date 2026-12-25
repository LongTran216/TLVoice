import numpy as np
import cv2
from vnvoice.removal_pro import repair

def test_empty():
    f=np.full((100,200,3),80,np.uint8)
    assert np.array_equal(repair(f,[]),f)

def test_strokes():
    f=np.full((100,200,3),80,np.uint8)
    cv2.putText(f,'TEST',(40,70),cv2.FONT_HERSHEY_SIMPLEX,0.8,(255,255,255),2)
    r=repair(f,[(35,45,90,30)])
    assert np.array_equal(r[:40],f[:40])
    assert np.abs(r.astype(float)-80).mean()<np.abs(f.astype(float)-80).mean()
    assert f.max()==255

def test_outside():
    f=np.zeros((20,20,3),np.uint8)
    assert np.array_equal(repair(f,[(50,50,2,2)]),f)

def test_pro_export(tmp_path):
    import subprocess
    from unittest.mock import patch
    from vnvoice.balanced_subtitle_removal import remove_balanced
    src=tmp_path/'src.mp4'; dst=tmp_path/'dst.mp4'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','testsrc2=size=320x180:rate=10:duration=1','-c:v','libx264',str(src)],check=True)
    with patch('vnvoice.tesseract_runtime.configure_pytesseract',return_value='tesseract'),patch('pytesseract.get_tesseract_version',return_value='5'),patch('pytesseract.get_languages',return_value=['chi_sim','eng']),patch('vnvoice.balanced_subtitle_removal._ocr_boxes',return_value=[(20,140,60,15)]):
        remove_balanced(src,dst,pro=True)
    assert dst.stat().st_size>1024
