"""Ephemeral, scene-local evidence thumbnails; never identity portraits."""
import math


def candidates(result, visual, limit=24):
    bursts={(b['start_ms'],b['end_ms']):b for b in visual['bursts']}
    chosen={}
    for r in result['results']:
        if r['status']!='experimental_association' or not r.get('audio_label'):
            continue
        b=bursts.get((r['start_ms'],r['end_ms']))
        if not b: continue
        for f in b['frames']:
            ms=f.get('actual_ms')
            if type(ms) not in (int,float) or not math.isfinite(ms) or not r['start_ms']<=ms<r['end_ms']: continue
            faces=[x for x in f.get('faces',[]) if x['tracklet']==r['tracklet']]
            if len(faces)!=1: continue
            box=faces[0].get('box',[])
            if len(box)!=4 or not all(type(v) in (int,float) and math.isfinite(v) for v in box): continue
            x,y,w,h=box
            if min(x,y)<0 or min(w,h)<=0 or x+w>1.000001 or y+h>1.000001: continue
            # Prefer larger face crops, not higher uncalibrated ASD logits.
            label=r['audio_label']; rank=w*h
            if label not in chosen or rank>chosen[label][0]:
                chosen[label]=(rank,dict(label=label,row=r['row'],ms=ms,box=box[:]))
    return [v[1] for v in sorted(chosen.values(),key=lambda v:-v[0])[:limit]]


def thumbnails(source, items, *, cancel=None):
    if not items: return {}
    import cv2
    cap=cv2.VideoCapture(str(source)); output={}
    try:
        if not cap.isOpened(): return output
        for item in items:
            if cancel and cancel(): raise InterruptedError('Đã dừng kiểm chứng hình ảnh')
            if not cap.set(cv2.CAP_PROP_POS_MSEC,item['ms']): continue
            ok,frame=cap.read(); ms=cap.get(cv2.CAP_PROP_POS_MSEC)
            if not ok or frame is None or not math.isfinite(ms) or abs(ms-item['ms'])>10: continue
            h,w=frame.shape[:2]; x,y,bw,bh=item['box']
            a,b,c,d=round(x*w),round(y*h),min(w,round((x+bw)*w)),min(h,round((y+bh)*h))
            if c-a<32 or d-b<32: continue
            crop=frame[b:d,a:c]; scale=min(1,128/max(c-a,d-b))
            crop=cv2.resize(crop,(max(1,round((c-a)*scale)),max(1,round((d-b)*scale))))
            ok,encoded=cv2.imencode('.jpg',crop,[cv2.IMWRITE_JPEG_QUALITY,80])
            if ok and encoded.nbytes<=65536: output[item['label']]=dict(row=item['row'],ms=ms,jpeg=encoded.tobytes())
    finally: cap.release()
    return output
