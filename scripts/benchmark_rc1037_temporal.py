"""A/B native recurring scene fixture, with lossless BGR source and real OCR."""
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
from vnvoice import __version__, removal_pro as pro
from vnvoice import balanced_subtitle_removal as removal


def main():
    p=argparse.ArgumentParser(); p.add_argument('--output',type=Path); args=p.parse_args()
    width,height=640,360
    frames=[]
    for level in (55,95):
        f=np.full((height,width,3),level,np.uint8)
        cv2.putText(f,'HELLO WORLD',(95,310),cv2.FONT_HERSHEY_SIMPLEX,1.55,(0,0,0),7,cv2.LINE_AA)
        cv2.putText(f,'HELLO WORLD',(95,310),cv2.FONT_HERSHEY_SIMPLEX,1.55,(255,255,255),2,cv2.LINE_AA)
        frames.append(f)
    counters={'ocr_calls':0,'visual_calls':0,'inpaint_calls':0}
    def counted(fn,key):
        def call(*a,**kw):
            counters[key]+=1
            return fn(*a,**kw)
        return call
    with tempfile.TemporaryDirectory() as td:
        src=Path(td)/'source.mkv'; dst=Path(td)/'output.mkv'
        subprocess.run(['ffmpeg','-v','error','-f','rawvideo','-pix_fmt','bgr24','-s',f'{width}x{height}','-r','10','-i','pipe:0','-c:v','ffv1','-pix_fmt','bgr0',str(src)],input=b''.join(frames[(i//5)%2].tobytes() for i in range(60)),check=True)
        start=time.perf_counter()
        with patch.object(cv2,'inpaint',counted(cv2.inpaint,'inpaint_calls')),patch.object(pro,'visual_boxes',counted(pro.visual_boxes,'visual_calls')),patch.object(removal,'_ocr_boxes',counted(removal._ocr_boxes,'ocr_calls')):
            removal.remove_balanced(src,dst,region=(0,230,width,130),languages='eng',sample_interval=.5,pro=True)
        elapsed=time.perf_counter()-start
        decoded=subprocess.check_output(['ffmpeg','-v','error','-i',str(dst),'-map','0:v:0','-f','rawvideo','-pix_fmt','bgr24','-'])
        report={'version':__version__,'fixture':'60 frames 640x360 10fps, 2 recurring exact BGR backgrounds with outlined caption, alternating 5-frame blocks, native OCR eng/OpenCV/FFmpeg','frames':len(decoded)//(width*height*3),'decoded_sha256':hashlib.sha256(decoded).hexdigest(),'elapsed_seconds':round(elapsed,3),**counters}
    payload=json.dumps(report,ensure_ascii=False,indent=2)
    print(payload)
    if args.output: args.output.parent.mkdir(parents=True,exist_ok=True); args.output.write_text(payload+'\n',encoding='utf-8')

if __name__=='__main__': main()
