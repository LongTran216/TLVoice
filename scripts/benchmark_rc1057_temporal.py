"""A/B two-frame donor reconstruction on lossless frames.

Run with PYTHONPATH=src against either RC1056 or RC1057. Detector boxes are
supplied deliberately so this measures restoration, not OCR accuracy. No model.
"""
import argparse
import json
import time
from pathlib import Path
from unittest.mock import patch
import cv2
import numpy as np
from vnvoice import __version__, removal_pro as pro
try:
    from vnvoice.motion_background import MotionBackground
except ImportError:
    MotionBackground=None


def measure(moving_box):
    rng=np.random.default_rng(40)
    base=cv2.GaussianBlur(rng.integers(0,200,(200,360,3),dtype=np.uint8),(3,3),0)
    yy,xx=np.indices(base.shape[:2])
    base=np.clip(base.astype('int16')+((xx//9+yy//11)%2*60)[:,:,None]-30,0,255).astype('uint8')
    roi=(20,45,320,140)
    samples=[]
    for i in range(12):
        clean=np.roll(base,20*i,axis=1)
        f=clean.copy(); x=125+(40*(i%2) if moving_box else 0); box=(x,95,85,30)
        cv2.putText(f,'TEST',(x+2,120),cv2.FONT_HERSHEY_SIMPLEX,.8,(255,255,255),2)
        samples.append((clean,f,box))
    elapsed=[]; max_retained=0
    for _ in range(3):
        motion=MotionBackground() if MotionBackground else None
        cache=pro.ProPatchCache(); error=0.; count=0
        repair_time=0.
        with patch.object(pro,'visual_boxes',return_value=[]):
            for clean,f,box in samples:
                kwargs={'motion':motion} if motion else {}
                start=time.perf_counter()
                out,_=pro.repair_checked(f,[box],roi,patch_cache=cache,**kwargs)
                repair_time+=time.perf_counter()-start
                max_retained=max(max_retained,getattr(motion,'retained_bytes',sum(a.nbytes for a in motion.previous[1:]) if motion and motion.previous else 0))
                x=box[0]; area=(slice(89,132),slice(x-6,x+91))
                error+=float(np.abs(out[area].astype('float32')-clean[area]).sum()); count+=out[area].size
        elapsed.append(repair_time)
    return {'frames':len(samples),'mae_caption_roi':round(error/count,6),'median_repair_ms':round(float(np.median(elapsed))*1000,3),'motion_attempts':motion.attempts if motion else 0,'motion_frames':motion.accepted if motion else 0,'replaced_pixels':motion.pixels if motion else 0,'older_pixels':getattr(motion,'older_pixels',0),'older_frames':getattr(motion,'older_frames',0),'retained_bytes':max_retained}


def main():
    p=argparse.ArgumentParser(); p.add_argument('--output',type=Path); args=p.parse_args()
    report={'version':__version__,'fixture':'12 lossless 360x200 synthetic frames; integer horizontal background motion 20px/frame; known caption boxes, OpenCV native; 3 repeats, median repair time only; no OCR or encoding in timing','fixed_caption':measure(False),'moving_caption':measure(True)}
    payload=json.dumps(report,indent=2); print(payload)
    if args.output: args.output.parent.mkdir(parents=True,exist_ok=True); args.output.write_text(payload+'\n',encoding='utf-8')

if __name__=='__main__': main()
