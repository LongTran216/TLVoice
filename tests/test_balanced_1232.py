"""Integration smoke test: real ffmpeg video encode, mocked OCR (no language pack needed)."""
import subprocess
from pathlib import Path
from unittest.mock import patch
import pytest


def test_balanced_end_to_end(tmp_path):
    pytest.importorskip('cv2'); pytest.importorskip('pytesseract')
    from vnvoice.balanced_subtitle_removal import remove_balanced, _validate_output
    src=tmp_path/'source.mp4'; dst=tmp_path/'clean.mp4'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','testsrc2=size=320x180:rate=10:duration=2',
                    '-f','lavfi','-i','sine=frequency=440:duration=2','-c:v','libx264',
                    '-pix_fmt','yuv420p','-c:a','aac','-shortest',str(src)],check=True)
    calls=[]
    with patch('vnvoice.tesseract_runtime.configure_pytesseract',return_value='tesseract'), \
         patch('pytesseract.get_tesseract_version',return_value='5'), \
         patch('pytesseract.get_languages',return_value=['chi_sim','eng']), \
         patch('vnvoice.balanced_subtitle_removal._ocr_boxes',return_value=[(20,140,60,15)]):
        remove_balanced(src,dst,on_progress=lambda n,t,s:calls.append((n,t,s)))
    _validate_output(dst)
    assert dst.stat().st_size>1024
    assert calls[-1][0]==calls[-1][1]
    assert src.exists()
    streams=subprocess.check_output(['ffprobe','-v','error','-show_entries','stream=codec_type',
                                      '-of','csv=p=0',str(dst)],text=True)
    assert 'audio' in streams and 'video' in streams


def test_balanced_rejects_original(tmp_path):
    from vnvoice.balanced_subtitle_removal import remove_balanced
    p=tmp_path/'same.mp4';p.write_bytes(b'dummy')
    with pytest.raises(ValueError,match='ghi đè'):
        remove_balanced(p,p)
