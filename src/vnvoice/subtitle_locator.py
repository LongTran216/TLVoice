"""Conservative OCR subtitle locator. Never treats arbitrary scene text as confirmed subtitles."""
from __future__ import annotations
from collections import defaultdict
from pathlib import Path
import tempfile


def union_boxes(boxes, width, height, padding=10):
    if not boxes:
        return None
    x0 = max(0, min(int(b[0]) for b in boxes)-padding)
    y0 = max(0, min(int(b[1]) for b in boxes)-padding)
    x1 = min(width, max(int(b[0]+b[2]) for b in boxes)+padding)
    y1 = min(height, max(int(b[1]+b[3]) for b in boxes)+padding)
    return (x0, y0, x1-x0, y1-y0) if x1>x0 and y1>y0 else None


def detect_frame(frame, languages='chi_sim+eng', *, bottom_fraction=.48, min_confidence=25):
    import cv2
    import pytesseract
    from pytesseract import Output
    from .tesseract_runtime import configure_pytesseract
    configure_pytesseract(languages=languages)
    height,width=frame.shape[:2]
    y0=int(height*(1-bottom_fraction))
    crop=frame[y0:]
    gray=cv2.cvtColor(crop,cv2.COLOR_BGR2GRAY)
    variants=[gray, cv2.equalizeHist(gray), cv2.threshold(gray,0,255,cv2.THRESH_BINARY+cv2.THRESH_OTSU)[1]]
    collected=[]
    for variant in variants:
        for psm in (6,11):
            data=pytesseract.image_to_data(variant,lang=languages,config=f'--psm {psm}',output_type=Output.DICT)
            for i,raw in enumerate(data['text']):
                if not str(raw).strip(): continue
                try: confidence=float(data['conf'][i])
                except (TypeError,ValueError): continue
                if confidence < min_confidence: continue
                x,y,w,h=(int(data[k][i]) for k in ('left','top','width','height'))
                if w<2 or h<2: continue
                collected.append((x,y+y0,w,h,confidence,str(raw).strip()))
    if not collected: return {'region':None,'hits':0,'confidence':0.0,'text':[]}
    # Deduplicate multiple preprocessing/PSM hits in the same position.
    unique={}
    for x,y,w,h,c,t in collected:
        key=(round(x/12),round(y/12),round(w/12),round(h/12))
        if key not in unique or unique[key][4]<c: unique[key]=(x,y,w,h,c,t)
    hits=list(unique.values())
    # Restrict to the most text-dense horizontal band to avoid unrelated signage.
    bands=defaultdict(list)
    for hit in hits: bands[round((hit[1]+hit[3]/2)/max(22,height*.055))].append(hit)
    selected=max(bands.values(),key=lambda b:(len(b),sum(v[4] for v in b)))
    region=union_boxes(selected,width,height)
    return {'region':region,'hits':len(selected),'confidence':round(sum(v[4] for v in selected)/len(selected),1),
            'text':[v[5] for v in selected]}


def inspect_samples(source, *, second=0, samples=5, languages='chi_sim+eng'):
    """Sample neighboring times, return a suggested editable region, not an export command."""
    import cv2
    from .subtitle_removal import preview_frame
    if not Path(source).is_file(): raise FileNotFoundError(source)
    samples=max(1,min(int(samples),9))
    times=[max(0,second+(i-(samples-1)//2)*.5) for i in range(samples)]
    results=[]
    with tempfile.TemporaryDirectory(prefix='vnvoice_ocr_samples_') as td:
        for i,t in enumerate(times):
            path=preview_frame(source,Path(td)/f'frame_{i}.jpg',second=t)
            frame=cv2.imread(str(path))
            if frame is None: continue
            result=detect_frame(frame,languages=languages)
            if result['region']: results.append(result)
    if not results: return {'region':None,'frames_with_text':0,'samples':samples,'message':'Không phát hiện chữ đủ tin cậy; hãy khoanh vùng thủ công.'}
    # Use best frame rather than unioning unrelated moving text across frames.
    best=max(results,key=lambda r:(r['hits'],r['confidence']))
    return {**best,'frames_with_text':len(results),'samples':samples,
            'message':'Vùng gợi ý từ OCR; hãy xác nhận trước khi xuất video.'}
