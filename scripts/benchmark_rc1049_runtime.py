"""Native OpenCV benchmark, known synthetic source/boxes, no OCR/model/encoding.
Run unchanged with either RC1048 or RC1049 on PYTHONPATH.
"""
import argparse, hashlib, json, statistics, time
from pathlib import Path
from unittest.mock import patch
import cv2
import numpy as np
from vnvoice import __version__
from vnvoice.motion_background import MotionBackground


def run():
    rng=np.random.default_rng(87)
    base=cv2.GaussianBlur(rng.integers(0,255,(1080,1920,3),dtype=np.uint8),(3,3),0)
    samples=[]
    roi=(0,780,1920,300)
    for i in range(8):
        clean=np.roll(base,20*i,axis=1); frame=clean.copy()
        x=800+40*(i%2); y=920; box=(x,y,200,40)
        cv2.putText(frame,'TEST SAMPLE',(x,y+31),cv2.FONT_HERSHEY_SIMPLEX,1,(255,255,255),2)
        region=(slice(y-4,y+44),slice(x-4,x+204))
        # Deterministic spatial candidate for isolated motion stage.
        patch_img=frame[region].copy(); changed=np.any(patch_img!=clean[region],axis=2)
        patch_img[changed]=100
        samples.append((frame,box,region,patch_img))
    original=cv2.boxFilter; calls=[]; times=[]
    def counted(a,*args,**kw):
        calls.append(a.size);return original(a,*args,**kw)
    for _ in range(5):
        motion=MotionBackground(); calls.clear(); digest=hashlib.sha256()
        start=time.perf_counter()
        with patch.object(cv2,'boxFilter',counted):
            for frame,box,region,patch_img in samples:
                _,out=motion.improve(frame,[box],roi,4,(region,patch_img))
                digest.update(out.tobytes())
        times.append(time.perf_counter()-start)
    return dict(version=__version__,frames=len(samples),size='1920x1080',roi=roi,filter_calls=len(calls),filter_elements=sum(calls),max_filter_elements=max(calls,default=0),max_filter_float32_bytes=4*max(calls,default=0),median_ms=round(statistics.median(times)*1000,3),accepted_frames=motion.accepted,changed_pixels=motion.pixels,output_sha256=digest.hexdigest())

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path);args=p.parse_args(); result=json.dumps(run(),indent=2);print(result)
    if args.output: args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(result+'\n',encoding='utf-8')
