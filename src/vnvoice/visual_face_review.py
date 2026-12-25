"""Optional, project-local anonymous cross-scene face similarity review.
No real-world identification, persistent embeddings, or speaker writeback.
"""
import argparse
import json
import math
from pathlib import Path
import numpy as np
from .visual_speaker_fusion import fuse
from .media_integrity import source_signature, ensure_distinct_audio_target


def plan(audio, visual, limit=24):
    if type(limit) is not int or not 1 <= limit <= 48:
        raise ValueError('Invalid window budget')
    result = fuse(audio, visual)
    bursts = {(b['start_ms'], b['end_ms']): b for b in visual['bursts']}
    groups = {}
    for r in result['results']:
        if r['status'] != 'experimental_association' or not r['audio_label'].strip():
            continue
        samples = []
        for f in bursts[r['start_ms'], r['end_ms']]['frames']:
            faces = [x for x in f['faces'] if x['tracklet'] == r['tracklet']]
            if len(faces) != 1: continue
            box = faces[0].get('box', [])
            if len(box) != 4 or not all(type(x) in (int,float) and math.isfinite(x) for x in box): continue
            x,y,w,h = box
            if min(x,y)<0 or min(w,h)<=0 or x+w>1.000001 or y+h>1.000001: continue
            samples.append((f['actual_ms'],box))
        if len(samples)<2: continue
        # Two temporally separated observations; no selecting only the largest face.
        a,b = samples[len(samples)//4],samples[3*len(samples)//4]
        if b[0]-a[0]<400: continue
        groups.setdefault(r['audio_label'], []).append(dict(row=r['row'],label=r['audio_label'],start_ms=r['start_ms'],samples=[a,b]))
    chosen=[]
    while groups and len(chosen)<limit:
        for label in list(groups):
            chosen.append(groups[label].pop(0))
            if not groups[label]: del groups[label]
            if len(chosen)==limit: break
    return sorted(chosen,key=lambda x:x['start_ms'])


def iou(a,b):
    x,y,w,h=a; X,Y,W,H=b
    overlap=max(0,min(x+w,X+W)-max(x,X))*max(0,min(y+h,Y+H)-max(y,Y))
    return overlap/max(1e-12,w*h+W*H-overlap)


def normalize(v):
    v=np.asarray(v,dtype=np.float64).reshape(-1)
    if v.shape!=(128,) or not np.isfinite(v).all() or np.linalg.norm(v)<1e-8:
        raise ValueError('Invalid SFace embedding')
    return v/np.linalg.norm(v)


class Reader:
    def __init__(self,source,yunet,sface):
        import cv2
        self.cv=cv2
        self.detector=cv2.FaceDetectorYN.create(str(yunet),'',(320,320),.85,.3,100,cv2.dnn.DNN_BACKEND_OPENCV,cv2.dnn.DNN_TARGET_CPU)
        self.net=cv2.FaceRecognizerSF.create(str(sface),'',cv2.dnn.DNN_BACKEND_OPENCV,cv2.dnn.DNN_TARGET_CPU)
        self.cap=cv2.VideoCapture(str(source))
        if not self.cap.isOpened():
            self.cap.release(); raise ValueError('Cannot open video')
    def close(self): self.cap.release()
    def __call__(self,ms,box):
        cv=self.cv
        if not self.cap.set(cv.CAP_PROP_POS_MSEC,ms): return None
        ok,frame=self.cap.read(); actual=self.cap.get(cv.CAP_PROP_POS_MSEC)
        if not ok or frame is None or not math.isfinite(actual) or abs(actual-ms)>10: return None
        h,w=frame.shape[:2]; scale=min(1,640/max(h,w))
        frame=cv.resize(frame,(max(1,round(w*scale)),max(1,round(h*scale))))
        h,w=frame.shape[:2]; self.detector.setInputSize((w,h))
        _,faces=self.detector.detect(frame)
        ranked=[]
        for face in ([] if faces is None else faces):
            if len(face)!=15 or not np.isfinite(face).all() or min(face[2:4])<40: continue
            x,y,bw,bh=face[:4]; score=iou(box,(x/w,y/h,bw/w,bh/h))
            ranked.append((score,face))
        ranked.sort(key=lambda p:p[0],reverse=True)
        if not ranked or ranked[0][0]<.65 or (len(ranked)>1 and ranked[0][0]-ranked[1][0]<.20): return None
        return normalize(self.net.feature(self.net.alignCrop(frame,ranked[0][1])))


def review(audio,visual,read,*,limit=24,cancel=None):
    selected=plan(audio,visual,limit); checked=[]; attempts=0
    for item in selected:
        vectors=[]
        for ms,box in item['samples']:
            if cancel and cancel(): raise InterruptedError('Cancelled')
            attempts+=1; v=read(ms,box)
            if v is not None: vectors.append(normalize(v))
        if len(vectors)==2 and float(vectors[0]@vectors[1])>=.60:
            checked.append((item,vectors))
    pairs=[]; comparisons=[]
    for i,(a,av) in enumerate(checked):
        for b,bv in checked[i+1:]:
            if a['row']==b['row']: continue
            scores=[float(x@y) for x in av for y in bv]
            status=None
            if a['label']!=b['label'] and min(scores)>=.60: status='possible_split_label'
            elif a['label']==b['label'] and max(scores)<=.25: status='possible_merged_label'
            relation='same' if min(scores)>=.60 else 'different' if max(scores)<=.25 else 'uncertain'
            comparison=dict(rows=[a['row'],b['row']],labels=[a['label'],b['label']],relation=relation,cosine_min=min(scores),cosine_max=max(scores))
            comparisons.append(comparison)
            if status: pairs.append(dict(comparison,status=status))
    return dict(schema=1,source=audio['source'],scope='experimental visual similarity only; manual acoustic verification required',selected=len(selected),attempts=attempts,valid_windows=len(checked),pairs=pairs,comparisons=comparisons)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('video','audio_report','visual_report','output'): p.add_argument(key)
    p.add_argument('--root',default='.'); p.add_argument('--limit',type=int,default=24)
    a=p.parse_args(); sig=source_signature(a.video)
    for path in (a.video,a.audio_report,a.visual_report): ensure_distinct_audio_target(path,a.output)
    audio,visual=[json.loads(Path(x).read_text(encoding='utf-8-sig')) for x in (a.audio_report,a.visual_report)]
    if audio.get('source')!=list(sig): raise ValueError('Source mismatch')
    from .visual_model_setup import paths,valid_yunet,sface_path,valid_sface
    yunet=paths(a.root)[0]; sface=sface_path(a.root)
    if not valid_yunet(yunet) or not valid_sface(sface): raise ValueError('Run INSTALL_VISUAL_SPEAKER.bat --sface')
    reader=Reader(a.video,yunet,sface)
    try: result=review(audio,visual,reader,limit=a.limit)
    finally: reader.close()
    if source_signature(a.video)!=sig: raise ValueError('Source changed')
    with Path(a.output).open('x',encoding='utf-8') as f: json.dump(result,f,ensure_ascii=False,allow_nan=False,indent=2)

if __name__=='__main__': main()
