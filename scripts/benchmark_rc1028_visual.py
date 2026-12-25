"""Native static-caption export and localized OCR refresh fixture (no model download)."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import time
from unittest.mock import patch
import cv2
import numpy as np
from vnvoice import balanced_subtitle_removal as removal
from vnvoice import __version__


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--output', type=Path)
    args=parser.parse_args()
    # Local change occupies only 2.08% of the thumbnail, below the global threshold.
    roi=(0,64,192,64); box=(40,78,16,16)
    tracker=removal.SubtitleBoxTracker(roi,30,3,threshold=13.)
    visible=np.full((128,192,3),50,np.uint8); visible[78:94,40:56]=240
    blank=np.full_like(visible,50)
    decisions=[bool(tracker.update(f,i,lambda f:[box] if f[80,42,0]==240 else [])) for i,f in enumerate([visible,blank,blank,blank])]
    with tempfile.TemporaryDirectory() as td:
        source=Path(td)/'source.mkv'; target=Path(td)/'output.mkv'
        subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=c=gray:s=640x360:r=10:d=6', '-vf','drawtext=text=HELLO WORLD:fontsize=44:fontcolor=white:borderw=2:x=120:y=280','-c:v','ffv1',str(source)],check=True)
        counters={'inpaint_calls':0,'ocr_calls':0}
        native_inpaint=cv2.inpaint; native_ocr=removal._ocr_boxes
        def inpaint(*a,**kw):
            counters['inpaint_calls']+=1
            return native_inpaint(*a,**kw)
        def ocr(*a,**kw):
            counters['ocr_calls']+=1
            return native_ocr(*a,**kw)
        start=time.perf_counter()
        with patch.object(cv2,'inpaint',inpaint),patch.object(removal,'_ocr_boxes',ocr):
            removal.remove_balanced(source,target,region=(0,230,640,130),languages='eng',sample_interval=.5,pro=True)
        seconds=time.perf_counter()-start
        decoded=subprocess.check_output(['ffmpeg','-v','error','-i',str(target),'-map','0:v:0','-f','rawvideo','-pix_fmt','bgr24','-'])
        result={'version':__version__,'fixture':'6s 640x360 10fps static caption, FFV1 source, Tesseract eng/OpenCV/FFmpeg native','local_fixture_boxes_present':decisions,'local_fixture_ocr_calls':tracker.calls,'native':{**counters,'elapsed_seconds':round(seconds,3),'decoded_sha256':hashlib.sha256(decoded).hexdigest(),'frames':len(decoded)//(640*360*3)}}
    payload=json.dumps(result,ensure_ascii=False,indent=2)
    print(payload)
    if args.output: args.output.write_text(payload+'\n',encoding='utf-8')

if __name__=='__main__': main()
