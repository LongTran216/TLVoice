"""Exact ROI reuse benchmark; excludes decode, inpaint and encode."""
import json,time,statistics
import cv2,numpy as np
from vnvoice.removal_pro import VisualBoxCache,visual_boxes

def main():
    rng=np.random.default_rng(315)
    f=np.zeros((1080,1920,3),np.uint8)
    f[800:]=rng.integers(20,100,(280,1920,3),dtype=np.uint8)
    cv2.putText(f,'SUBTITLE TEST',(600,980),cv2.FONT_HERSHEY_SIMPLEX,2,(0,0,0),8)
    cv2.putText(f,'SUBTITLE TEST',(600,980),cv2.FONT_HERSHEY_SIMPLEX,2,(255,255,255),2)
    roi=(0,800,1920,280); n=60
    def run(cached):
        cache=VisualBoxCache(); t=time.perf_counter()
        out=[cache.get(f,roi) if cached else visual_boxes(f,roi) for _ in range(n)]
        return time.perf_counter()-t,out
    a=[];b=[]
    for _ in range(3):
        x,o=run(False); y,p=run(True); assert o==p; a.append(x); b.append(y)
    print(json.dumps(dict(frames=n,roi=roi,old_seconds=statistics.median(a),new_seconds=statistics.median(b),equal=True,scope='exact static ROI; visual detection only'),indent=2))
if __name__=='__main__': main()
