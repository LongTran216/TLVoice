"""CPU-only sparse subtitle localization. Produces editable proposals, not automatic render."""
import math
import hashlib, json
from pathlib import Path
import subprocess
from contextlib import closing
from .video_ocr import frames, probe, check_cancel, FLAGS, ExactFrameCache, atomic_json
from .timed_regions import region_filter, MAX_INTERVALS
from .resource_runtime import cpu_budget
from .media_integrity import source_signature, source_unchanged


def boxes_from_tsv(raw, width, height, minimum=45):
    bands = {}
    for line in raw.decode('utf-8-sig', 'replace').splitlines():
        c = line.split('\t', 11)
        if len(c) != 12: continue
        try:
            if int(c[0]) != 5 or not math.isfinite(float(c[10])) or float(c[10]) < minimum or not c[11].strip(): continue
            x,y,w,h = map(int,c[6:10])
        except (ValueError, OverflowError): continue
        if w <= 0 or h <= 0 or x < 0 or y < 0 or x+w > width or y+h > height: continue
        bands.setdefault(tuple(c[2:5]), []).append((x,y,w,h))
    if not bands: return None
    # Select the strongest line group by word count, then width.
    group=list(max(bands.values(), key=lambda b:(len(b),sum(v[2] for v in b))))
    # Include nearby aligned subtitle lines, but not unrelated distant text.
    left=min(v[0] for v in group); right=max(v[0]+v[2] for v in group)
    top=min(v[1] for v in group); bottom=max(v[1]+v[3] for v in group)
    line_height=max(v[3] for v in group)
    for other in bands.values():
        if other == group: continue
        l=min(v[0] for v in other); r=max(v[0]+v[2] for v in other)
        t=min(v[1] for v in other); b=max(v[1]+v[3] for v in other)
        overlap=min(right,r)-max(left,l)
        gap=max(t-bottom,top-b,0)
        if overlap >= .4*min(right-left,r-l) and gap <= 1.5*line_height and max(bottom,b)-min(top,t)<=4*line_height:
            group.extend(other)
    x=min(v[0] for v in group); y=min(v[1] for v in group)
    r=max(v[0]+v[2] for v in group); b=max(v[1]+v[3] for v in group)
    return x,y,r-x,b-y


def compact_proposals(rows, *, max_growth=1.25):
    """Merge touching similar proposals without filling unobserved gaps.

    The union may cover a little extra background; never shrink detected text.
    Keep original order and refuse to merge overlapping time intervals.
    """
    out=[]
    for row in rows:
        if out:
            a=out[-1]; b=row
            if abs(a[5]-b[4])<1e-6:
                x=min(a[0],b[0]); y=min(a[1],b[1])
                r=max(a[0]+a[2],b[0]+b[2]); t=max(a[1]+a[3],b[1]+b[3])
                area=(r-x)*(t-y)
                overlap=max(0,min(a[0]+a[2],b[0]+b[2])-max(a[0],b[0]))*max(0,min(a[1]+a[3],b[1]+b[3])-max(a[1],b[1]))
                if overlap and area<=max_growth*min(a[2]*a[3],b[2]*b[3]):
                    out[-1]=(x,y,r-x,t-y,a[4],b[5]); continue
        out.append(row)
    return out


def track_regions(source, *, start, end, search_roi, language='chi_sim', step=0.5, cancel=None, progress=None, checkpoint_dir=None, expected_source=None):
    from .ocr_setup import ready_runtime
    check_cancel(cancel)
    signature = source_signature(source)
    if expected_source is not None and signature != expected_source:
        raise RuntimeError('Nguồn đã thay đổi trong lúc chờ. Hãy kiểm tra lại vùng tìm chữ.')
    width,height,duration=probe(source)
    if not all(math.isfinite(v) for v in (start,end,step)) or not 0<=start<end<=duration+.001 or not .25<=step<=2:
        raise ValueError('Khoảng quét hoặc bước thời gian không hợp lệ')
    x,y,w,h=map(int,search_roi)
    if min(x,y)<0 or min(w,h)<2 or x+w>width or y+h>height: raise ValueError('Vùng tìm kiếm không hợp lệ')
    count=math.ceil((end-start)/step)
    if count>MAX_INTERVALS: raise ValueError('Khoảng quét quá dài; chia video thành đoạn')
    exe,folder=ready_runtime(language,'system')
    cmd=[str(exe),'stdin','stdout',*(['--tessdata-dir',str(folder)] if folder else []),'-l',language,'--psm','6','-c','tessedit_create_tsv=1','-c','tessedit_create_txt=0']
    def locate(img):
        ih,iw=img.shape
        import os, time
        with subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=FLAGS,env={**os.environ,'OMP_THREAD_LIMIT':str(cpu_budget(2))}) as p:
            data=f'P5\n{iw} {ih}\n255\n'.encode()+img.tobytes(); deadline=time.monotonic()+20
            try:
                while True:
                    check_cancel(cancel)
                    if time.monotonic()>deadline: raise TimeoutError('OCR vùng quá thời gian')
                    try: raw,err=p.communicate(input=data,timeout=.25); break
                    except subprocess.TimeoutExpired: data=None
            finally:
                if p.poll() is None: p.kill();p.communicate()
            if p.returncode: raise RuntimeError(err.decode('utf-8','replace')[-500:])
        return boxes_from_tsv(raw,iw,ih)
    cache=ExactFrameCache(locate,capacity=256)
    rows=[]; scanned=0; resumed=0; checkpoint=None
    if checkpoint_dir is not None:
        identity=[signature,start,end,[x,y,w,h],language,step,str(exe),Path(exe).stat().st_mtime_ns,'roi-v2']
        if folder:
            identity.extend((p.name,p.stat().st_size,p.stat().st_mtime_ns) for p in sorted(Path(folder).glob('*.traineddata')) if p.stem in language.split('+'))
        key=hashlib.sha256(json.dumps(identity).encode()).hexdigest()
        checkpoint=Path(checkpoint_dir)/(key+'.json')
        try:
            saved=json.loads(checkpoint.read_text(encoding='utf-8'))
            n=saved['scanned']; saved_rows=[tuple(r) for r in saved['rows']]
            if type(n) is not int or not 0<=n<=count: raise ValueError('Invalid checkpoint')
            if saved_rows:
                if len(saved_rows)>MAX_INTERVALS: raise ValueError("Invalid checkpoint size")
                for row in saved_rows: region_filter([row],width,height,duration)
                if any(r[4]<start-1e-6 or r[5]>min(end,start+n*step)+1e-6 for r in saved_rows): raise ValueError('Invalid checkpoint interval')
            rows=saved_rows; scanned=resumed=n
        except (OSError,ValueError,TypeError,KeyError,IndexError): pass
    def verify_source():
        if not source_unchanged(source, signature):
            raise RuntimeError('Nguồn đã thay đổi trong lúc tìm vùng chữ. Hãy chọn lại nguồn.')

    def save():
        if checkpoint:
            verify_source()
            atomic_json(checkpoint, {'scanned': scanned, 'rows': rows})

    with closing(frames(source,(x,y,w,h),1/step,cancel,start=start,length=end-start)) as stream:
        for i,img in stream:
            check_cancel(cancel)
            if i<resumed: continue
            a=start+i*step
            if a>=end: break
            ih,iw=img.shape
            box=cache(img)
            if box:
                bx,by,bw,bh=box
                # Quantized outward padding stabilizes adjacent sampled regions.
                l=max(1,math.floor((x+bx*w/iw-12)/16)*16); t=max(1,math.floor((y+by*h/ih-12)/16)*16)
                r=min(width-1,math.ceil((x+(bx+bw)*w/iw+12)/16)*16); b=min(height-1,math.ceil((y+(by+bh)*h/ih+12)/16)*16)
                if r-l>=2 and b-t>=2:
                    row=(l,t,r-l,b-t,a,min(end,a+step))
                    if rows and rows[-1][:4]==row[:4] and abs(rows[-1][5]-a)<1e-6: rows[-1]=(*row[:4],rows[-1][4],row[5])
                    else: rows.append(row)
            scanned+=1
            save()
            if progress: progress(min(scanned,count),count,'Theo dõi vùng chữ')
    check_cancel(cancel)
    verify_source()
    if scanned < max(1,count-1): raise RuntimeError('Video kết thúc sớm khi theo dõi vùng chữ')
    raw_count=len(rows)
    rows=compact_proposals(rows)
    if rows: region_filter(rows,width,height,duration)
    if checkpoint: checkpoint.unlink(missing_ok=True)
    return {'rows':rows,'raw_regions':raw_count,'resumed':resumed,'sampled':scanned,'ocr_calls':cache.calls,'cache_hits':cache.hits,'scope':'Sparse OCR proposal; review before export'}
