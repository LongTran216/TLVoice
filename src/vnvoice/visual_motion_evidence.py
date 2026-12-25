"""Bounded, experimental audio/visual motion diagnostics, not an ASD classifier.

All track IDs are local. No identity, speech or TTS assignment is performed.
"""
import math
import subprocess
from collections import defaultdict


def burst_plan(intervals, limit=1200, step_ms=80):
    """Select whole contiguous 1.6 s bursts; never thin their individual frames."""
    from .visual_speech_probe import plan
    if type(step_ms) is not int or not 40 <= step_ms <= 100:
        raise ValueError('Motion step must be 40–100 ms')
    if type(limit) is not int or not 1 <= limit <= 10000:
        raise ValueError('Invalid sampling budget')
    # Reuse interval validation; merge independently without expanding long videos.
    intervals=list(intervals)
    plan(intervals, 500, 1)
    merged=[]
    for a,b in sorted(intervals):
        if merged and a <= merged[-1][1]:
            merged[-1]=(merged[-1][0],max(b,merged[-1][1]))
        else: merged.append((a,b))
    size=1600//step_ms
    span=size*step_ms
    counts=[(b-a+span-1)//span for a,b in merged]
    total=sum(counts)
    slots=min(total,limit//size)
    # Include at most one partial burst when the entire budget is smaller than a burst.
    if not slots and total: slots=1
    indices=[i*total//slots for i in range(slots)] if slots else []
    result=[]; offset=0; j=0; remaining=limit
    for (a,b),n in zip(merged,counts):
        while j<len(indices) and indices[j]<offset+n and remaining:
            lo=a+(indices[j]-offset)*span; hi=min(b,lo+span)
            times=list(range(lo,min(hi,lo+remaining*step_ms),step_ms))
            if times: result.append((lo,min(hi,times[-1]+step_ms),times)); remaining-=len(times)
            j+=1
        offset+=n
    return result,total


def patches(frame, box):
    """Normalized grayscale lower/upper-face patches; no face crops are persisted."""
    import cv2
    import numpy as np
    h,w=frame.shape[:2]; x,y,bw,bh=box
    a=max(0,round(x*w)); b=max(0,round(y*h)); c=min(w,round((x+bw)*w)); d=min(h,round((y+bh)*h))
    if c-a<32 or d-b<32: return None
    face=cv2.resize(cv2.cvtColor(frame[b:d,a:c],cv2.COLOR_BGR2GRAY),(48,48)).astype(np.float32)/255
    return face[29:43,10:38].copy(),face[8:22,10:38].copy()


def decode_audio(video, lo, hi):
    """Bounded PCM from the same source; missing audio is not silence evidence."""
    import numpy as np
    from .runtime_diagnostics import require_executable
    try:
        cmd=[require_executable('ffmpeg'),'-nostdin','-v','error','-ss',str(lo/1000),'-i',str(video),'-t',str((hi-lo)/1000),'-map','0:a:0','-vn','-ac','1','-ar','16000','-f','s16le','pipe:1']
        r=subprocess.run(cmd,capture_output=True,check=True,timeout=20,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        if len(r.stdout)%2: return None
        pcm=np.frombuffer(r.stdout,dtype='<i2').astype(np.float32)/32768
        # Reject partial/offset-looking clips rather than pad silence.
        if len(pcm)<round((hi-lo)*16)-160: return None
        return pcm[:round((hi-lo)*16)]
    except (OSError, RuntimeError, subprocess.SubprocessError):
        return None


def correlation(x,y):
    import numpy as np
    if len(x)<12 or len(x)!=len(y): return None
    x=np.asarray(x,dtype=float); y=np.asarray(y,dtype=float)
    if not np.all(np.isfinite(x)) or not np.all(np.isfinite(y)) or x.std()<1e-4 or y.std()<1e-4: return None
    return float(np.clip(np.corrcoef(x,y)[0,1],-1,1))


def inspect_burst(rows, pcm, start_ms, step_ms):
    """Compare consecutive mouth/upper-face patches and aligned RMS, never rank speakers."""
    import numpy as np
    tracks=defaultdict(list); previous={}; last=None
    for row in rows:
        ms=row.get('actual_ms'); current={}
        if row.get('status') not in ('face_present','no_face_detected') or ms is None:
            previous={}; last=None; continue
        if last is None or not .5*step_ms<=ms-last<=1.5*step_ms: previous={}
        for face in row.get('faces',[]):
            ident=face['tracklet']; patch=face.get('_patch')
            if patch is None: continue
            current[ident]=patch
            if ident not in previous: continue
            mouth=float(np.mean(np.abs(patch[0]-previous[ident][0])))
            upper=float(np.mean(np.abs(patch[1]-previous[ident][1])))
            rms=None
            if pcm is not None:
                a=round((last-start_ms)*16); b=round((ms-start_ms)*16)
                if 0<=a<b<=len(pcm): rms=float(np.sqrt(np.mean(pcm[a:b]**2)))
            tracks[ident].append((mouth,upper,rms))
        previous=current; last=ms
    results=[]
    for ident, samples in sorted(tracks.items()):
        pairs=[(max(0,m-u),r) for m,u,r in samples if r is not None]
        score=correlation([x for x,y in pairs],[y for x,y in pairs])
        results.append(dict(tracklet=ident,motion_pairs=len(samples),audio_pairs=len(pairs),mouth_motion_mean=float(np.mean([m for m,u,r in samples])),upper_motion_mean=float(np.mean([u for m,u,r in samples])),motion_audio_correlation=score,status='diagnostic_only' if score is not None else 'insufficient_evidence'))
    return results


def scan_motion(intervals, reader, detector, patch_reader, audio_reader, *, step_ms=80, limit=1200, cancel=None, scene_cut=None, asd=None, asd_limit=24, priority_windows=()):
    from .visual_tracklets import Tracklets
    import time
    if asd is not None and (step_ms!=40 or type(asd_limit) is not int or not 1<=asd_limit<=100):
        raise ValueError("ASD requires 40 ms step and 1–100 call budget")
    bursts,total=burst_plan(intervals,limit,step_ms)
    # Process complete bursts in alternating risk/representative order. No
    # additional crops are retained across bursts. Return chronological evidence.
    priority = set(map(tuple, priority_windows))
    if priority and asd is not None:
        from collections import deque
        urgent = deque(b for b in bursts if b[:2] in priority)
        ordinary = deque(b for b in bursts if b[:2] not in priority)
        bursts = []
        while urgent or ordinary:
            if urgent: bursts.append(urgent.popleft())
            if ordinary: bursts.append(ordinary.popleft())
    asd_calls=0
    output=[]; completed=0; cancelled=False; detector_seconds=0.; audio_seconds=0.
    tracker=Tracklets(max_gap_ms=round(step_ms*1.5))
    for lo,hi,times in bursts:
        if cancel and cancel(): cancelled=True; break
        tracker.reset(); tracker.scene+=1; prev=None; rows=[]
        for requested in times:
            if cancel and cancel(): cancelled=True; break
            frame,actual=reader(requested)
            row=dict(requested_ms=requested,actual_ms=None,status='unavailable',faces=[])
            if frame is not None and isinstance(actual,(int,float)) and math.isfinite(actual) and actual>=0:
                row['actual_ms']=actual
                if abs(actual-requested)<=step_ms/2:
                    t=time.perf_counter(); boxes=detector(frame); detector_seconds+=time.perf_counter()-t
                    cut=prev is not None and (scene_cut is None or scene_cut(prev,frame))
                    row['faces']=tracker.update(actual,boxes,cut=cut)
                    row['status']='face_present' if boxes else 'no_face_detected'
                    for face in row['faces']:
                        face['_patch']=patch_reader(frame,face['box'])
                        if asd is not None and asd_calls<asd_limit and len(row['faces'])<=8:
                            from .visual_active_speaker import face_crop
                            face['_asd_crop']=face_crop(frame,face['box'])
                    prev=frame
                else: row['status']='timestamp_mismatch'
            if row['status'] in ('unavailable','timestamp_mismatch'):
                tracker.reset(); tracker.scene+=1; prev=None
            rows.append(row); completed+=1
        if cancelled or (cancel and cancel()): cancelled=True; break
        t=time.perf_counter(); pcm=audio_reader(lo,hi); audio_seconds+=time.perf_counter()-t
        if cancel and cancel(): cancelled=True; break
        tracks=inspect_burst(rows,pcm,lo,step_ms)
        asd_result=None
        if asd is not None:
            from .visual_active_speaker import inspect_asd
            asd_result=inspect_asd(rows,pcm,lo,hi,step_ms,asd,asd_limit-asd_calls,cancel=cancel) if asd_calls<asd_limit else dict(status="budget_deferred",calls=0,seconds=0.,tracks=[])
            asd_calls+=asd_result['calls']
            if cancel and cancel(): cancelled=True; break
        for row in rows:
            for face in row['faces']:
                face.pop('_patch',None); face.pop('_asd_crop',None)
        item=dict(start_ms=lo,end_ms=hi,frames=rows,audio_status='available' if pcm is not None else 'unavailable',tracks=tracks)
        if asd_result is not None: item['asd']=asd_result
        output.append(item)
    output.sort(key=lambda b:b["start_ms"])
    return dict(schema=4 if asd is not None else 3,scope='experimental ASD raw scores; no identity or assignment' if asd is not None else 'motion/audio diagnostics only; not active speaker, identity, silence or speaker assignment',planned=sum(len(t) for _,_,t in bursts),planned_bursts=len(bursts),uncapped_bursts=total,completed=completed,cancelled=cancelled,detector_seconds=detector_seconds,audio_seconds=audio_seconds,bursts=output)
