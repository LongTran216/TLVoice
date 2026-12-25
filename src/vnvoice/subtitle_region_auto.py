"""Bounded visual region proposal; never treats scene text as verified dialogue."""
import os
import math
import re
import subprocess
from collections import defaultdict
from .video_ocr import probe, region_preview, check_cancel, FLAGS


def text_lines(raw, width, height):
    groups = defaultdict(list)
    for line in raw.decode('utf-8-sig', 'replace').splitlines():
        c = line.split('\t', 11)
        if len(c) != 12:
            continue
        try:
            score = float(c[10]); x,y,w,h = map(int,c[6:10])
        except ValueError:
            continue
        if not math.isfinite(score) or score < 45 or min(w,h)<2 or min(x,y)<0 or x+w>width or y+h>height:
            continue
        groups[tuple(c[1:5])].append((x,y,w,h,c[11]))
    result=[]
    for words in groups.values():
        text=''.join(v[4] for v in words)
        if len(re.findall(r'[\u3400-\u9fff]',text))<3:
            continue
        x=min(v[0] for v in words)/width; y=min(v[1] for v in words)/height
        r=max(v[0]+v[2] for v in words)/width; b=max(v[1]+v[3] for v in words)/height
        if .02<=b-y<=.17 and r-x>=.08 and x<.65 and r>.35:
            result.append((x,y,r,b,text))
    return result


def propose_region(observations):
    """Require recurring location, distinct text and distinct sample times."""
    bands=defaultdict(list)
    for second, lines in observations:
        for x,y,r,b,text in lines:
            bands[round((y+b)/2/.05)].append((second,x,y,r,b,text))
    candidates=[]
    for key in bands:
        rows=[r for k in (key-1,key,key+1) for r in bands.get(k,[])]
        count=len({r[0] for r in rows}); diversity=len({r[5] for r in rows})
        if count>=3 and diversity>=3:
            x=max(0,min(.05,min(r[1] for r in rows)-.05)); y=max(0,min(r[2] for r in rows)-.025)
            right=min(1,max(.95,max(r[3] for r in rows)+.05)); bottom=min(1,max(r[4] for r in rows)+.025)
            if bottom-y<=.28:
                candidates.append((count,diversity, float(y>=.5), (x,y,right-x,bottom-y),rows[0][0]))
    if not candidates: return None
    best=max(candidates,key=lambda r:r[:3]); return {'fractions':best[3],'second':best[4],'support':best[0]}


def scan_region(source, *, automatic=True, samples=16, cancel=None, progress=None):
    from .ocr_setup import ready_runtime
    from PIL import Image
    import io
    from .media_integrity import source_signature, source_unchanged
    signature=source_signature(source)
    _,_,duration=probe(source)
    result={'fractions':(.08,.70,.84,.29),'second':min(duration/2,1.),'support':0,'duration':duration}
    if automatic:
        exe,folder=ready_runtime('chi_sim','system')
        samples=max(3,min(24,int(samples))); observations=[]
        previews={}
        for i in range(samples):
            check_cancel(cancel)
            second=duration*(i+.5)/samples
            frame=region_preview(source,second,duration=duration)
            previews[second]=frame
            with Image.open(io.BytesIO(frame)) as im: width,height=im.size
            cmd=[str(exe),'stdin','stdout','-l','chi_sim','--psm','11']
            if folder: cmd+=['--tessdata-dir',str(folder)]
            cmd+=['tsv']
            raw=subprocess.check_output(cmd,input=frame,timeout=20,creationflags=FLAGS,env={**os.environ,"OMP_THREAD_LIMIT":"2"})
            observations.append((second,text_lines(raw,width,height)))
            if progress: progress(i+1,samples,'Tìm vùng phụ đề')
        result.update(propose_region(observations) or {})
    check_cancel(cancel)
    result['frame']=(previews.get(result['second']) if automatic else None)
    if result['frame'] is None:
        result['frame']=region_preview(source,result['second'],duration=duration)
    if not source_unchanged(source,signature):
        raise RuntimeError('Video nguồn thay đổi khi tìm vùng phụ đề')
    return result
