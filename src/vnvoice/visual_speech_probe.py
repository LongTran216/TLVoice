"""Experimental local face-presence evidence. Never assigns speaker identities."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import tempfile
import time
from .media_integrity import source_signature, source_unchanged, ensure_distinct_audio_target


def plan(intervals, step_ms=500, limit=1200):
    if type(step_ms) is not int or not 200 <= step_ms <= 5000 or type(limit) is not int or not 1 <= limit <= 10000:
        raise ValueError('Invalid sampling budget')
    spans=[]
    for a,b in intervals:
        if type(a) is not int or type(b) is not int or not 0 <= a < b:
            raise ValueError('Invalid speech interval')
        spans.append((a,b))
    merged=[]
    for a,b in sorted(spans):
        if merged and a <= merged[-1][1]:
            merged[-1]=(merged[-1][0],max(b,merged[-1][1]))
        else: merged.append((a,b))
    total=sum((b-a+step_ms-1)//step_ms for a,b in merged)
    # Uniformly distribute limited samples across the entire speech timeline.
    indices=[i*total//min(total,limit) for i in range(min(total,limit))] if total else []
    result=[]; offset=0; j=0
    for a,b in merged:
        count=(b-a+step_ms-1)//step_ms
        while j<len(indices) and indices[j]<offset+count:
            result.append(min(b-1,a+(indices[j]-offset)*step_ms+step_ms//2)); j+=1
        offset+=count
    return result,total


def scan(intervals, reader, detector, *, step_ms=500, limit=1200, cancel=None, track=False, scene_cut=None):
    times,total=plan(intervals,step_ms,limit)
    rows=[]; elapsed=0.0; cancelled=False
    from .visual_tracklets import Tracklets
    tracker=Tracklets(max_gap_ms=min(1500,step_ms+250)) if track else None
    previous_frame=None
    for requested in times:
        if cancel and cancel(): cancelled=True; break
        frame,actual=reader(requested)
        row={'requested_ms':requested,'actual_ms':None,'status':'unavailable','face_count':None}
        if frame is not None and isinstance(actual,(int,float)) and math.isfinite(actual) and actual>=0:
            row['actual_ms']=actual
            if abs(actual-requested)<=150:
                t=time.perf_counter(); detected=detector(frame); elapsed+=time.perf_counter()-t
                if tracker is not None:
                    cut=previous_frame is not None and (scene_cut is None or scene_cut(previous_frame,frame))
                    row['faces']=tracker.update(actual,detected,cut=cut)
                    row['scene']=tracker.scene
                    previous_frame=frame
                    count=len(detected)
                else: count=detected
                if type(count) is not int or count<0: raise ValueError('Invalid face count')
                row.update(status='face_present' if count else 'no_face_detected',face_count=count)
            else: row['status']='timestamp_mismatch'
        if tracker is not None and row['status'] in ('unavailable','timestamp_mismatch'):
            tracker.reset(); tracker.scene+=1; previous_frame=None
        if cancel and cancel(): cancelled=True; break
        rows.append(row)
    return dict(schema=2 if track else 1,scope='face presence only; not active speaker, identity or absence of speech',planned=len(times),uncapped=total,completed=len(rows),cancelled=cancelled,detector_seconds=elapsed,frames=rows)


def run(video, model, intervals, **kwargs):
    import cv2
    video,model=Path(video),Path(model)
    signature=source_signature(video); model_signature=source_signature(model)
    if model.stat().st_size<1024: raise ValueError('Invalid YuNet model')
    digest=hashlib.sha256(model.read_bytes()).hexdigest()
    motion=bool(kwargs.get('motion')); track=bool(kwargs.get('track'))
    asd=kwargs.get('asd')
    if asd is not None and not motion: raise ValueError('ASD requires motion mode')
    cap=cv2.VideoCapture(str(video))
    try:
        if not cap.isOpened(): raise RuntimeError('Cannot open video')
        net=cv2.FaceDetectorYN.create(str(model),'',(320,320),0.85,0.3,100,cv2.dnn.DNN_BACKEND_OPENCV,cv2.dnn.DNN_TARGET_CPU)
        def reader(ms):
            if not cap.set(cv2.CAP_PROP_POS_MSEC,ms): return None,None
            ok,frame=cap.read()
            return (frame,float(cap.get(cv2.CAP_PROP_POS_MSEC))) if ok else (None,None)
        def detector(frame):
            h,w=frame.shape[:2]; scale=min(1,640/max(h,w))
            if scale<1: frame=cv2.resize(frame,(max(1,round(w*scale)),max(1,round(h*scale))))
            net.setInputSize((frame.shape[1],frame.shape[0])); _,faces=net.detect(frame)
            if not (track or motion): return 0 if faces is None else len(faces)
            boxes=[]; H,W=frame.shape[:2]
            for face in ([] if faces is None else faces):
                x,y,w,h=map(float,face[:4]); a=max(0,x)/W; b=max(0,y)/H; c=min(W,x+w)/W; d=min(H,y+h)/H
                if c>a and d>b: boxes.append((a,b,c-a,d-b))
            return boxes
        def scene_cut(a,b):
            # Small spatial color comparison, not an identity model.
            import numpy as np
            a=cv2.resize(a,(32,32)).astype('float32'); b=cv2.resize(b,(32,32)).astype('float32')
            return float(np.mean(np.abs(a-b)))/255 > .22
        if kwargs.pop('motion',False):
            from .visual_motion_evidence import scan_motion, patches, decode_audio
            kwargs.pop('track',None)
            from .visual_frame_reader import DenseFrameReader
            dense_reader=DenseFrameReader(cap,cv2.CAP_PROP_POS_MSEC,kwargs.get('step_ms',80))
            result=scan_motion(intervals,dense_reader,detector,patches,lambda lo,hi:decode_audio(video,lo,hi),scene_cut=scene_cut,**kwargs)
            result['decoder_stats']=dense_reader.stats
            if asd is not None:
                result['asd_model_sha256']=getattr(asd,'model_sha256',None)
                result['scope']='experimental ASD raw scores and motion diagnostics; no speaker identity or assignment'
        else:
            result=scan(intervals,reader,detector,scene_cut=scene_cut,**kwargs)
    finally: cap.release()
    if not source_unchanged(video,signature) or not source_unchanged(model,model_signature): raise RuntimeError('Source or model changed during scan')
    result.update(source=list(signature),model_sha256=digest,opencv=cv2.__version__)
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('video'); p.add_argument('intervals',help='JSON array of [start_ms,end_ms] speech windows'); p.add_argument('model'); p.add_argument('output'); p.add_argument('--step-ms',type=int,default=None); p.add_argument('--limit',type=int,default=1200)
    p.add_argument('--track',action='store_true',help='Experimental anonymous spatial tracklets')
    p.add_argument('--motion',action='store_true',help='Experimental dense motion/audio diagnostics, no speaker assignment')
    p.add_argument('--asd-repo',help='Trusted local official Light-ASD source directory')
    p.add_argument('--asd-weights',help='Local official Light-ASD checkpoint')
    p.add_argument('--asd-limit',type=int,default=24)
    a=p.parse_args(); output=Path(a.output)
    if bool(a.asd_repo)!=bool(a.asd_weights): p.error('Both --asd-repo and --asd-weights are required')
    if a.asd_weights and (not a.motion or a.step_ms not in (None,40)): p.error('ASD requires --motion --step-ms 40')
    for source in (a.video,a.model,a.intervals): ensure_distinct_audio_target(source,output)
    intervals=json.loads(Path(a.intervals).read_text(encoding='utf-8-sig'))
    extra={}
    if a.asd_weights:
        ensure_distinct_audio_target(a.asd_weights,output)
        from .visual_active_speaker import LightASDCPU
        extra=dict(asd=LightASDCPU(a.asd_repo,a.asd_weights),asd_limit=a.asd_limit)
    result=run(a.video,a.model,intervals,step_ms=a.step_ms if a.step_ms is not None else (40 if a.asd_weights else 80 if a.motion else 500),limit=a.limit,track=a.track,motion=a.motion,**extra)
    output.parent.mkdir(parents=True,exist_ok=True)
    temp=None
    try:
        with tempfile.NamedTemporaryFile(mode='w',encoding='utf-8',dir=output.parent,delete=False) as f:
            temp=Path(f.name); json.dump(result,f,ensure_ascii=False,allow_nan=False,indent=2)
        os.replace(temp,output)
    finally:
        if temp is not None: temp.unlink(missing_ok=True)
    print(f"Scanned {result['completed']}/{result['planned']} frames; {result['scope']}")

if __name__=='__main__': main()
