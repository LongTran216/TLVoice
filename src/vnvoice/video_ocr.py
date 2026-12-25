"""Bounded, offline subtitle extraction. Coarse scan uses a sampling grid; optional refinement uses source PTS."""
import hashlib
import json
import math
import os
import queue
import re
import subprocess
import threading
import tempfile
import time
import unicodedata
from dataclasses import asdict, replace
from difflib import SequenceMatcher
from collections import Counter, OrderedDict
from pathlib import Path

from .runtime_diagnostics import require_executable
from .resource_runtime import cpu_budget, coordinated_model
from .video_tools import Cue

PROFILES = {'fast': 2, 'balanced': 4, 'adaptive': 8, 'dynamic': 12, 'smart_hybrid': 8, 'foreground': 8, 'precise': 12}
FLAGS = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
_JSON_WRITE_LOCK = threading.Lock()


def atomic_json(path, value):
    from .atomic_storage import write_json
    write_json(path, value, create_parent=True, replace_lock=_JSON_WRITE_LOCK)


def check_cancel(cancel):
    if cancel is not None and cancel.is_set():
        raise InterruptedError('Đã dừng quét phụ đề; có thể tiếp tục từ checkpoint.')


def normal(text):
    return ''.join(c for c in unicodedata.normalize('NFKC', text).casefold() if not c.isspace())


def probe(source):
    raw = subprocess.check_output([require_executable('ffprobe'), '-v','error','-select_streams','v:0', '-show_streams','-show_format','-of','json',str(source)], timeout=30, creationflags=FLAGS)
    info = json.loads(raw); v = info['streams'][0]
    duration = float(v.get('duration') or info['format']['duration'])
    if not math.isfinite(duration) or duration <= 0: raise ValueError('Video không có thời lượng hợp lệ')
    return int(v['width']), int(v['height']), duration


def roi_pixels(width, height, fractions):
    x,y,w,h = map(float, fractions)
    if not all(math.isfinite(v) for v in (x,y,w,h)) or min(x,y)<0 or min(w,h)<=0 or x+w>1.000001 or y+h>1.000001:
        raise ValueError('Vùng quét không hợp lệ')
    # Crop in native coordinates, before downscaling.
    a,b = min(width-2,round(x*width)),min(height-2,round(y*height))
    return a,b,min(width-a,max(2,round(w*width))),min(height-b,max(2,round(h*height)))


class BatchPageError(RuntimeError):
    """Batch output cannot be safely mapped to input frames."""


def _parse_tesseract_pages(raw, count, language):
    pages=[{} for _ in range(count)]; scores=[[] for _ in range(count)]; seen=set()
    for line in raw.decode('utf-8-sig','replace').splitlines():
        cols=line.split('\t',11)
        if len(cols)!=12: continue
        try: page=int(cols[1])-1; score=float(cols[10])
        except ValueError: continue
        if not 0<=page<count: raise BatchPageError('Số trang OCR không hợp lệ')
        seen.add(page)
        if score<0 or not cols[11].strip(): continue
        pages[page].setdefault(tuple(cols[2:5]),[]).append(cols[11]); scores[page].append(score/100)
    if len(seen)!=count: raise BatchPageError('Thiếu kết quả ảnh trong nhóm OCR')
    results=[]
    for lines, values in zip(pages,scores):
        text='\n'.join(' '.join(v) for v in lines.values())
        if 'chi_' in language:
            text=re.sub(r'(?<=[\u3400-\u9fff])[ \t]+(?=[\u3400-\u9fff])','',text)
        results.append((text,sum(values)/len(values) if values else 0.))
    return results


def tesseract_reader(language, model_profile="system", runtime=None):
    from .ocr_setup import ready_runtime
    exe, folder = runtime or ready_runtime(language, model_profile)
    exe=str(Path(exe).resolve())
    model_args = ["--tessdata-dir",str(Path(folder).resolve())] if folder else []
    def pgm(image):
        h,w=image.shape
        return f'P5\n{w} {h}\n255\n'.encode()+image.tobytes()
    def run(source, *, cwd=None, count=1, cancel=None, output_format="tsv"):
        # One OCR process and model initialization per group, no extra dependency.
        import time
        cmd=[exe,source,'stdout',*model_args,'-l',language,'--psm','6','-c',f'tessedit_create_tsv={int(output_format == "tsv")}','-c',f'tessedit_create_txt={int(output_format == "txt")}']
        deadline=time.monotonic()+20*count
        with subprocess.Popen(cmd,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=FLAGS,cwd=cwd,env={**os.environ,'OMP_THREAD_LIMIT':str(cpu_budget(2))}) as proc:
            try:
                while True:
                    check_cancel(cancel)
                    if time.monotonic()>=deadline: raise TimeoutError('Nhận dạng chữ quá thời gian chờ')
                    try:
                        stdout,stderr=proc.communicate(timeout=.25)
                        break
                    except subprocess.TimeoutExpired:
                        pass
            finally:
                if proc.poll() is None: proc.kill(); proc.communicate()
            if proc.returncode: raise RuntimeError(stderr.decode('utf-8','replace')[-500:])
        if output_format == 'txt':
            return stdout.decode('utf-8', 'strict').strip()
        return _parse_tesseract_pages(stdout,count,language)
    def single(image, cancel=None):
        # File input avoids an incomplete stdin write after a timed communicate
        # retry. Keep polling cancellable without resubmitting image bytes.
        check_cancel(cancel)
        with tempfile.TemporaryDirectory(prefix='vnocr_single_') as folder:
            path=Path(folder)/'frame.pgm'
            path.write_bytes(pgm(image))
            try:
                return run(str(path),cancel=cancel)[0]
            except BatchPageError:
                text=run(str(path),cancel=cancel,output_format='txt')
                check_cancel(cancel)
                if 'chi_' in language:
                    text=re.sub(r'(?<=[\u3400-\u9fff])[ \t]+(?=[\u3400-\u9fff])','',text)
                return text,0.
    def read(image): return single(image)
    def batch(images, cancel=None):
        check_cancel(cancel)
        if not images: return []
        if len(images)==1: return [single(images[0],cancel)]
        with tempfile.TemporaryDirectory(prefix='vnocr_') as folder:
            root=Path(folder); names=[]
            for i,image in enumerate(images):
                name=f'{i:03d}.pgm'; (root/name).write_bytes(pgm(image)); names.append(name)
            (root/'images.txt').write_text('\n'.join(names)+'\n',encoding='ascii')
            try:
                return run('images.txt',cwd=folder,count=len(images),cancel=cancel)
            except BatchPageError:
                # Never guess which frame is blank; retry each frame in order.
                results=[]
                for image in images:
                    check_cancel(cancel)
                    results.append(single(image,cancel))
                return results
    read.batch=batch
    return read


def rapid_reader(model_dir):
    from .resource_runtime import current_model_task, OCR_TASKS
    threads = cpu_budget(4)
    if current_model_task() in OCR_TASKS:
        from .rapid_model_cache import acquire
        return acquire(model_dir, threads, _build_rapid_reader)
    return _build_rapid_reader(model_dir, threads)


def _build_rapid_reader(model_dir, threads):
    # Explicit local files; never select a model by a remote registry name alone.
    root=Path(model_dir)
    names={'Det.model_path':'det.onnx','Cls.model_path':'cls.onnx','Rec.model_path':'rec.onnx'}
    missing=[v for v in names.values() if not (root/v).is_file() or not (root/v).stat().st_size]
    if missing: raise RuntimeError('Thiếu model OCR cục bộ: '+', '.join(missing)+' tại '+str(root))
    try: from rapidocr import RapidOCR, EngineType, OCRVersion, ModelType
    except ImportError as exc: raise RuntimeError('Chưa cài RapidOCR. Xem hướng dẫn OCR trong reports.') from exc
    import numpy as np
    params={k:str((root/v).resolve()) for k,v in names.items()}
    from .gpu_runtime import ocr_cuda_enabled
    use_cuda = ocr_cuda_enabled()
    params.update({'EngineConfig.onnxruntime.intra_op_num_threads':threads,
                   'EngineConfig.onnxruntime.inter_op_num_threads':1,
                   'EngineConfig.onnxruntime.use_cuda':use_cuda, 'EngineConfig.onnxruntime.use_dml':False})
    # Require embedded character metadata or an explicit local dictionary.
    import onnxruntime as ort
    meta_options=ort.SessionOptions()
    meta_options.intra_op_num_threads=1; meta_options.inter_op_num_threads=1
    meta_options.graph_optimization_level=ort.GraphOptimizationLevel.ORT_DISABLE_ALL
    metadata=ort.InferenceSession(str(root/'rec.onnx'), sess_options=meta_options, providers=['CPUExecutionProvider']).get_modelmeta().custom_metadata_map
    if not metadata.get('character'):
        if not (root/'dict.txt').is_file(): raise RuntimeError('Model rec thiếu từ điển nhúng và dict.txt')
        params['Rec.rec_keys_path']=str((root/'dict.txt').resolve())
    for stage in ('Det','Cls','Rec'): params[stage+'.engine_type']=EngineType.ONNXRUNTIME
    for stage in ('Det','Cls','Rec'): params[stage+'.ocr_version']=OCRVersion.PPOCRV5
    for stage in ('Det','Cls','Rec'):
        params[stage+'.lang_type']='ch'
        params[stage+'.model_type']=ModelType.SERVER if root.name=='server' and stage in ('Det','Rec') else ModelType.MOBILE
    engine=RapidOCR(params=params)
    def read(image):
        result=engine(np.repeat(image[:,:,None],3,axis=2),use_cls=False)
        texts=result.txts if result.txts is not None else []
        scores=result.scores if result.scores is not None else []
        return '\n'.join(texts),float(sum(scores)/len(scores)) if len(scores) else 0.
    return read


def frames(source, roi, fps, cancel, *, start=None, length=None, native=False):
    import numpy as np
    x,y,w,h=roi
    # Keep thin strokes: cap width at 1600, upscale very small crops up to 2x.
    ow=min(1600,max(2,w*2 if w<640 else w)); oh=max(2,round(h*ow/w))
    cmd=[require_executable('ffmpeg'),'-nostdin','-hide_banner','-loglevel','error','-threads',str(cpu_budget(2)),'-filter_threads','1','-noautorotate','-an','-sn','-dn',*(['-ss',str(start)] if start is not None else []),'-i',str(source),*(['-t',str(length)] if length is not None else []),'-map','0:v:0','-an','-sn','-vf',f'crop={w}:{h}:{x}:{y}:exact=1,fps={fps}:start_time=0,scale={ow}:{oh}:flags=bicubic,format=gray','-f','rawvideo','-pix_fmt','gray','pipe:1']
    if native:
        if start is None or length is None or not 0 < length <= 2:
            raise ValueError('Cửa sổ PTS phải có độ dài tối đa 2 giây')
        cmd[cmd.index('error')] = 'info'
        # Trim before showinfo so the logged timestamps correspond to output frames.
        pos=cmd.index('-t'); del cmd[pos:pos+2]
        pos=cmd.index('-vf')+1
        cmd[pos]=cmd[pos].replace(f'fps={fps}:start_time=0,','').replace('format=gray',f'format=gray,trim=end={length:.9f},showinfo')
        cmd[cmd.index('-f'):cmd.index('-f')]=['-fps_mode','passthrough']
    import tempfile
    with tempfile.TemporaryFile() as err:
        p=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=err,creationflags=FLAGS)
        q=queue.Queue(maxsize=2); stop=threading.Event()
        def put(item):
            while not stop.is_set():
                try: q.put(item,timeout=.2); return
                except queue.Full: pass
        def pump():
            try:
                while not stop.is_set():
                    data=p.stdout.read(ow*oh)
                    if not data: break
                    if len(data)!=ow*oh: raise RuntimeError('Khung hình FFmpeg bị cắt cụt')
                    put(data)
                put(None)
            except Exception as e: put(e)
        thread=threading.Thread(target=pump,daemon=True);thread.start()
        try:
            import time
            last=time.monotonic(); i=0; native_images=[]
            while True:
                check_cancel(cancel)
                try: data=q.get(timeout=.25)
                except queue.Empty:
                    if time.monotonic()-last>60: raise TimeoutError('FFmpeg không trả khung hình trong 60 giây')
                    continue
                last=time.monotonic()
                if isinstance(data,Exception): raise data
                if data is None: break
                img=np.frombuffer(data,dtype=np.uint8).reshape(oh,ow)
                if native:
                    if (i+1)*ow*oh > 64*1024*1024 or i>=240:
                        raise ValueError('Cửa sổ PTS vượt giới hạn bộ nhớ')
                    native_images.append(img)
                else:
                    yield i,img
                i+=1
            if p.wait(timeout=10):
                err.seek(0);raise RuntimeError(err.read().decode('utf-8','replace')[-500:])
            if native:
                err.seek(0)
                records=re.findall(r'\bn:\s*(\d+)\s+pts:\s*-?\d+\s+pts_time:\s*([^\s]+)',err.read().decode('utf-8','replace'))
                if len(records)!=len(native_images) or any(int(n)!=j for j,(n,_) in enumerate(records)):
                    raise RuntimeError('Không ghép được PTS với khung hình gốc')
                previous=-1
                for (_,stamp),img in zip(records,native_images):
                    check_cancel(cancel)
                    ms=round((start+float(stamp))*1000)
                    if ms<previous or ms<0 or ms>round((start+length)*1000)+1:
                        raise RuntimeError('PTS không hợp lệ trong cửa sổ OCR')
                    previous=ms
                    yield ms,img
        finally:
            stop.set()
            if p.poll() is None: p.kill()
            p.wait();thread.join(timeout=2);p.stdout.close()


def _han_count(text):
    return sum('\u3400' <= c <= '\u9fff' for c in text)


def ocr_quality_warning(rows, language):
    """Review-only quality gate; never silently delete mixed-language text."""
    texts=[r for r in rows if str(r.get('text','')).strip()]
    if not texts:
        return 'Không phát hiện chữ. Kiểm tra vùng quét và vị trí video.'
    low=sum(not math.isfinite(float(r.get('confidence',0))) or float(r.get('confidence',0))<.45 for r in texts)
    han=sum(_han_count(str(r['text']))>0 for r in texts)
    if language in ('chi_sim','chi_tra') and han==0 and any(any(c.isalpha() for c in str(r['text'])) for r in texts):
        return 'Không tìm thấy chữ Hán trong chế độ chỉ tiếng Trung; kiểm tra vùng quét hoặc chọn ngôn ngữ hỗn hợp nếu phù hợp.'
    if language.startswith('chi_') and han==0 and low/len(texts)>=.8:
        return 'Không tìm thấy chữ Hán; phần lớn mẫu có điểm thấp. Chọn chỉ tiếng Trung, vùng sát chữ và thử lọc nền nếu phù hợp.'
    if low/len(texts)>=.8:
        return 'Phần lớn kết quả có điểm engine thấp; kiểm tra vùng chữ, ngôn ngữ và model trước khi dùng.'
    return ''


def _similar_subtitle(a, b):
    """Conservative matching of long Chinese lines; short text stays exact."""
    a,b=normal(a),normal(b)
    if a==b: return bool(a)
    if min(_han_count(a),_han_count(b)) < 7: return False
    a=''.join(c for c in a if c.isalnum())
    b=''.join(c for c in b if c.isalnum())
    if min(len(a),len(b))/max(len(a),len(b)) < .72: return False
    # Preserve meaningful numeric changes rather than smoothing them away.
    if re.findall(r'\d+',a)!=re.findall(r'\d+',b): return False
    return SequenceMatcher(None,a,b,autojunk=False).ratio() >= .74


def build_cues(samples, fps, duration, *, language=None):
    """Temporal consensus over OCR observations, not one cue per spelling.

    Only bridge short, noisy non-Han observations bounded by similar Han lines.
    Keep raw observations in the checkpoint; never synthesize new text.
    """
    from functools import lru_cache
    normalize = lru_cache(maxsize=2048)(normal)
    similar = lru_cache(maxsize=2048)(_similar_subtitle)
    han_count = lru_cache(maxsize=2048)(_han_count)
    items=[(i,str(text).strip(),float(score)) for i,text,score in samples]
    # Repair isolated recognition failures between corroborating observations.
    max_gap=max(1,round(fps*.5))
    j=0
    while j<len(items):
        if han_count(items[j][1])>=7:
            j+=1; continue
        k=j
        while k<len(items) and han_count(items[k][1])<7: k+=1
        if j and k<len(items) and k-j<=max_gap and similar(items[j-1][1],items[k][1]):
            # Do not swallow real short Chinese lines, numbers or good Latin text.
            noise=all((not t or (han_count(t)==0 and not re.search(r'\d',t))) and (not t or c<.85) for _,t,c in items[j:k])
            if noise and items[k][0]-items[j-1][0]==k-j+1:
                replacement=max((items[j-1],items[k]),key=lambda v:v[2])[1]
                items[j:k]=[(i,replacement,0.) for i,_,_ in items[j:k]]
        j=k
    if language in ('chi_sim','chi_tra'):
        # Explicit Chinese-only mode: isolated low-confidence Latin noise is not
        # a subtitle. Only suppress it near evidence of actual Chinese writing.
        for j,(i,t,c) in enumerate(items):
            if t and not han_count(t) and c<.5 and not re.search(r'\d',t):
                near=items[max(0,j-max_gap):j]+items[j+1:j+1+max_gap]
                if any(han_count(v)>=2 for _,v,_ in near): items[j]=(i,'',0.)
    rows=[]; active=[]
    def finish():
        if not active: return
        variants=Counter()
        totals=Counter()
        best={}
        for v in active:
            _,t,c=v
            key=normalize(t)
            variants[key]+=1
            totals[key]+=c
            if key not in best or c>best[key][2]: best[key]=v
        # Frequency first, then confidence. Keep the first observed spelling on ties.
        winner=max(variants,key=lambda key:(variants[key],totals[key]/variants[key]))
        chosen=best[winner]
        start=round(active[0][0]*1000/fps); end=min(round(duration*1000),round((active[-1][0]+1)*1000/fps))
        if start<end:
            rows.append(dict(start_ms=start,end_ms=end,text=chosen[1],confidence=chosen[2],count=len(active),review=chosen[2]<.85 or len(active)==1 or len(variants)>1 or any(c==0 for _,_,c in active)))
    for pos,(i,text,score) in enumerate(items):
        if not text or i>=duration*fps:
            finish();active=[];continue
        # A persistent exact new spelling can be a real subtitle change, even if similar.
        stable_change=(active and normalize(text)!=normalize(active[-1][1]) and pos+1<len(items) and normalize(items[pos+1][1])==normalize(text) and len(active)>=2 and normalize(active[-2][1])==normalize(active[-1][1]) and min(score,items[pos+1][2],active[-1][2],active[-2][2])>=.85)
        anchor=active[0][1] if active else ''
        if active and (i!=active[-1][0]+1 or stable_change or not similar(anchor,text)):
            finish();active=[]
        active.append((i,text,score))
    finish()
    return rows


def outlined_text_image(image):
    """Optional white glyph / black outline filter, independent of OpenCV."""
    import numpy as np
    from PIL import Image, ImageFilter
    pixels=np.asarray(image,dtype=np.uint8)
    radius=4 if pixels.shape[1]>=800 else 2
    local_min=np.asarray(Image.fromarray(pixels).filter(ImageFilter.MinFilter(radius*2+1)))
    mask=(pixels>=210)&(local_min<55)
    # No useful glyph evidence: preserve the original image.
    if mask.mean()<.001 or mask.mean()>.40: return pixels
    return np.where(mask,0,255).astype(np.uint8)


def outlined_reader(reader):
    def read(image): return reader(outlined_text_image(image))
    if hasattr(reader,'batch'):
        def batch(images,cancel=None):
            check_cancel(cancel)
            return reader.batch([outlined_text_image(img) for img in images],cancel=cancel)
        read.batch=batch
    return read


def prepared_frames(stream, outlined=False):
    """Cache identity must describe the actual image given to the OCR engine."""
    try:
        for index, image in stream:
            yield index, outlined_text_image(image) if outlined else image
    finally:
        stream.close()


def hybrid_match(rows, speech, *, cancel=None):
    """Only mutually unique, overlapping, similar text may replace ASR text. No timing mutation."""
    check_cancel(cancel)
    left, right, first = Counter(), Counter(), {}
    from .interval_index import IntervalIndex
    from functools import lru_cache
    index = IntervalIndex(rows, lambda r: (r['start_ms'], r['end_ms']))
    normalize = lru_cache(maxsize=2048)(normal)
    @lru_cache(maxsize=2048)
    def compatible(a, b):
        if a == b: return True
        if re.findall(r"\d+",a)!=re.findall(r"\d+",b): return False
        # Upper bound on SequenceMatcher ratio; cannot reject a valid match.
        if 2*min(len(a),len(b))/(len(a)+len(b)) < .72: return False
        return SequenceMatcher(None,a,b,autojunk=False).ratio()>=.72
    for i,c in enumerate(speech):
        check_cancel(cancel)
        a = normalize(c.text)
        if len(a)<3: continue
        for j in index.hits(c.start_ms,c.end_ms):
            r=rows[j]
            check_cancel(cancel)
            if r['review']: continue
            # A brief boundary collision is not sufficient evidence to replace speech.
            overlap = min(c.end_ms,r['end_ms']) - max(c.start_ms,r['start_ms'])
            if overlap * 2 < max(c.end_ms-c.start_ms,r['end_ms']-r['start_ms']): continue
            b=normalize(r['text'])
            if len(b)<3: continue
            if compatible(a,b):
                left[i] += 1
                right[j] += 1
                first.setdefault(i,j)
    check_cancel(cancel)
    matched={i:j for i,j in first.items() if left[i]==1 and right[j]==1}
    return [replace(c,text=rows[matched[i]]['text']) if i in matched else c for i,c in enumerate(speech)],matched


def load_checkpoint(path, limit):
    state=json.loads(Path(path).read_text(encoding='utf-8'))
    samples=state['samples']; calls=state['calls']
    if not isinstance(samples,list) or len(samples)>limit or type(calls) is not int or not 0<=calls<=len(samples) or type(state.get('complete')) is not bool:
        raise ValueError('Checkpoint OCR không hợp lệ')
    for i, row in enumerate(samples):
        if not isinstance(row,list) or len(row)!=3 or type(row[0]) is not int or row[0]!=i or not isinstance(row[1],str) or type(row[2]) not in (int,float) or not 0<=row[2]<=1:
            raise ValueError('Mẫu OCR checkpoint không hợp lệ')
    return state


@coordinated_model
def preview_ocr(source, second, *, fractions, language, engine='tesseract', model_profile='system', model_dir=None, cancel=None, progress=None, outlined=False, crosscheck=False):
    """Read three local samples; no project mutation and no network."""
    width,height,duration=probe(source)
    roi=roi_pixels(width,height,fractions)
    start=max(0,min(float(second),max(0,duration-.25)))
    reader=rapid_reader(model_dir) if engine=='rapid' else tesseract_reader(language,model_profile)
    if crosscheck:
        if engine!='rapid': raise ValueError('Đối chiếu chỉ hỗ trợ RapidOCR')
        reader=verify_reader(reader,tesseract_reader(language,model_profile),language=language)
    stream=prepared_frames(frames(source,roi,4,cancel,start=start,length=min(.75,duration-start)),outlined)
    results=[]
    try:
        from itertools import islice
        group=list(islice(stream,3))
        cache=ExactFrameCache(reader,capacity=8)
        if hasattr(reader,'batch'): cache.prefetch([img for _,img in group],cancel=cancel)
        for i,img in group:
            check_cancel(cancel)
            text,score=cache(img)
            score=float(score)
            results.append({'time_ms':round((start+i/4)*1000),'text':text,'confidence':max(0.,min(1.,score)) if math.isfinite(score) else 0.})
            if progress: progress(len(results),3,'Thử OCR vùng chọn')
            if len(results)>=3: break
    finally: stream.close()
    if not results: raise RuntimeError('Không đọc được mẫu thử OCR')
    return results


class ExactFrameCache:
    """Task-local bounded cache; only byte-identical images share results."""
    def __init__(self, reader, capacity=128):
        self.reader = reader
        self.capacity = max(1, int(capacity))
        self.entries = OrderedDict()
        self.calls = 0
        self.hits = 0
        self.flat_skips = 0
        self.skip_flat = False

    @staticmethod
    def key(image):
        return (image.shape, str(image.dtype), hashlib.sha256(memoryview(image) if image.flags.c_contiguous else image.tobytes()).digest())

    def prefetch(self, images, cancel=None, *, keys=None, evaluated_keys=None):
        pending={}
        requested=set()
        if keys is None:
            pairs=((image,self.key(image)) for image in images)
        else:
            pairs=zip(images,keys,strict=True)
        for image,key in pairs:
            requested.add(key)
            if key in self.entries: self.entries.move_to_end(key)
            elif key not in pending: pending[key]=image
        if len(requested)>self.capacity: raise ValueError("OCR batch exceeds cache capacity")
        if self.skip_flat:
            for key,image in list(pending.items()):
                if self.is_flat(image):
                    self.entries[key]=('',0.)
                    self.flat_skips+=1
                    del pending[key]
        # Protect all requested entries from eviction during prefetch.
        for key in requested:
            if key in self.entries: self.entries.move_to_end(key)
        while len(self.entries)>self.capacity: self.entries.popitem(last=False)
        if not pending: return 0
        if len(pending)>self.capacity: raise ValueError("OCR batch exceeds cache capacity")
        values=self.reader.batch(list(pending.values()),cancel=cancel)
        if len(values)!=len(pending): raise RuntimeError('Thiếu kết quả nhóm OCR')
        for key,value in zip(pending,values):
            if evaluated_keys is not None: evaluated_keys.add(key)
            self.entries[key]=value
            self.calls+=1
            if len(self.entries)>self.capacity: self.entries.popitem(last=False)
        return len(pending)

    @staticmethod
    def is_flat(image):
        import numpy as np
        return image.ndim == 2 and image.dtype == np.uint8 and image.size > 0 and int(image.min()) == int(image.max())

    def __call__(self, image):
        return self.read_key(image, self.key(image))

    def read_key(self, image, key):
        if key in self.entries:
            self.hits += 1
            self.entries.move_to_end(key)
            return self.entries[key]
        if self.skip_flat and self.is_flat(image):
            value = ('',0.)
            self.flat_skips += 1
        else:
            value = self.reader(image)
            self.calls += 1
        self.entries[key] = value
        if len(self.entries) > self.capacity:
            self.entries.popitem(last=False)
        return value


@coordinated_model
def extract_video_ocr(source, *, fractions=(.08,.70,.84,.29), profile='balanced', language='chi_sim+eng', engine='tesseract', model_dir=None, model_profile='system', checkpoint_dir=None, progress=None, cancel=None, reader=None, force_rescan=False, crosscheck=False, _session=None, outlined=False):
    import numpy as np
    from .media_integrity import source_signature, source_unchanged
    source=Path(source).resolve();stat=source.stat(); signature=source_signature(source); width,height,duration=probe(source)
    fps=PROFILES[profile]; roi=roi_pixels(width,height,fractions)
    identity=[str(source),stat.st_size,stat.st_mtime_ns,roi,profile,language,engine,str(model_dir),'ocr-v3',signature]
    if profile in ('dynamic','smart_hybrid','foreground'): identity.append('dynamic-light-v1')
    flat_enabled = reader is None and engine == 'tesseract' and profile in ('balanced','dynamic','smart_hybrid','foreground') and not outlined and not crosscheck
    if flat_enabled: identity.append('flat-empty-v1')
    if profile=='foreground': identity.append('foreground-endpoints-v1')
    if outlined: identity.append('outlined-white-v1')
    if reader is not None: identity.append('injected-reader')
    elif engine=='tesseract': identity.append('batch-explicit-tsv-v2')
    runtime=None
    if reader is None and engine=='tesseract':
        from .ocr_setup import ready_runtime
        runtime=ready_runtime(language,model_profile)
        exe,folder=runtime
        identity.extend([model_profile,exe,Path(exe).stat().st_mtime_ns])
        if folder:
            identity.extend((p.name,p.stat().st_size,p.stat().st_mtime_ns) for p in sorted(folder.glob('*.traineddata')) if p.stem in language.split('+'))
    if engine=='rapid' and model_dir:
        identity.extend((p.name,p.stat().st_size,p.stat().st_mtime_ns) for p in sorted(Path(model_dir).glob('*')) if p.is_file())
    secondary_runtime=None
    if crosscheck:
        if engine != 'rapid' or reader is not None:
            raise ValueError('Đối chiếu chỉ hỗ trợ RapidOCR với Tesseract cục bộ')
        from .ocr_setup import ready_runtime
        secondary_runtime=ready_runtime(language,model_profile)
        exe,folder=secondary_runtime
        identity.extend(['crosscheck-v4-language',model_profile,exe,Path(exe).stat().st_mtime_ns])
        if folder:
            identity.extend((p.name,p.stat().st_size,p.stat().st_mtime_ns) for p in sorted(Path(folder).glob('*.traineddata')) if p.stem in language.split('+'))
    key=hashlib.sha256(json.dumps(identity).encode()).hexdigest()[:24]
    checkpoint=Path(checkpoint_dir)/f'{key}.json' if checkpoint_dir else None
    samples=[]; calls=0; light_reused=0; foreground_reused=0
    if checkpoint and checkpoint.is_file() and not force_rescan:
        try:
            state=load_checkpoint(checkpoint, max(1,math.ceil(duration*fps))+2)
        except (ValueError, OSError, TypeError, KeyError, RecursionError, OverflowError):
            state={'samples':[], 'calls':0, 'complete':False}
        samples=state['samples'];calls=state['calls'];light_reused=state.get('light_reused',0)
        if type(light_reused) is not int or not 0<=light_reused<=len(samples): light_reused=0
        foreground_reused=state.get('foreground_reused',0)
        if type(foreground_reused) is not int or not 0<=foreground_reused<=len(samples): foreground_reused=0
        completed_rows = build_cues(samples,fps,duration,language=language) if state.get('complete') and samples else None
        if state.get('complete') and not completed_rows:
            samples=[]; calls=0; light_reused=0; foreground_reused=0
        if state.get('complete') and len(samples)>=max(1,math.ceil(duration*fps)-1):
            check_cancel(cancel)
            if not source_unchanged(source, signature):
                raise RuntimeError('Nguồn video đã thay đổi khi đọc checkpoint OCR')
            if progress: progress(1,1,'OCR · checkpoint hoàn tất')
            return dict(rows=completed_rows,fps=fps,roi=roi,calls=calls,samples=len(samples),checkpoint=str(checkpoint),duration=duration, dynamic_scan=({'light_reused':light_reused,'grid_fps':fps} | ({'foreground_reused':foreground_reused} if profile=='foreground' else {})) if profile in ('dynamic','smart_hybrid','foreground') else None)
    if reader is None: reader=rapid_reader(model_dir) if engine=='rapid' else tesseract_reader(language,model_profile,runtime)
    if crosscheck:
        reader=verify_reader(reader,tesseract_reader(language,model_profile,secondary_runtime),language=language)
    cached_reader=ExactFrameCache(reader, capacity=512)
    cached_reader.skip_flat = flat_enabled
    if _session is not None: _session.update(reader=reader, cache=cached_reader)
    total=max(1,math.ceil(duration*fps)); last=None; text='';score=0.; last_ocr=-fps; last_key=None
    def save(complete=False):
        if checkpoint and source_unchanged(source, signature): atomic_json(checkpoint,dict(samples=samples,calls=calls,complete=complete,light_reused=light_reused,foreground_reused=foreground_reused))
    stream=prepared_frames(frames(source,roi,fps,cancel),outlined)
    prepaid=set()
    batch_keys={}
    def grouped():
        if not hasattr(reader,'batch'):
            yield from stream; return
        # Small groups bound latency, temporary disk usage and cancellation delay.
        remaining=(pair for pair in stream if pair[0]>=len(samples))
        while True:
            group=take_batch(remaining)
            if not group: break
            check_cancel(cancel)
            prepaid.clear()  # Only the current batch can be consumed.
            batch_keys.clear()
            batch_keys.update((i,cached_reader.key(img)) for i,img in group)
            cached_reader.prefetch([img for _,img in group],cancel=cancel,keys=list(batch_keys.values()),evaluated_keys=prepaid)
            yield from group
    def dynamic_samples():
        from .dynamic_visual import read_group
        remaining=(pair for pair in stream if pair[0]>=len(samples))
        while True:
            group=take_batch(remaining)
            if not group: break
            before=cached_reader.calls
            if profile=='foreground' and not (outlined or crosscheck):
                from .foreground_visual import read_foreground_group
                values=read_foreground_group(group,reader,cached_reader,cancel)
            else:
                values=read_group(group,reader,cached_reader,cancel,allow_light_reuse=not (outlined or crosscheck))
            # Charge actual composite OCR calls once, after the whole group.
            yield values,cached_reader.calls-before
    try:
        if profile in ('dynamic','smart_hybrid','foreground'):
            for values,delta in dynamic_samples():
                batch_samples=[]; batch_reused=0; batch_foreground=0
                for i,text,score,reused in values:
                    if i!=len(samples)+len(batch_samples): raise RuntimeError('Mất thứ tự mẫu OCR động')
                    text='\n'.join(line.strip() for line in str(text).splitlines() if line.strip())
                    score=float(score); score=max(0.,min(1.,score)) if math.isfinite(score) else 0.
                    batch_samples.append([i,text,score]); batch_reused+=int(reused is True); batch_foreground+=int(reused=='foreground')
                check_cancel(cancel)
                samples.extend(batch_samples); calls+=delta; light_reused+=batch_reused; foreground_reused+=batch_foreground
                if values[-1][0]//(fps*10)!=(values[0][0]-1)//(fps*10): save()
                if progress: progress(min(len(samples),total-1),total,f'OCR động · {calls} lượt OCR · {foreground_reused} mẫu nét chữ đã tái sử dụng' if profile=='foreground' else f'OCR động · {calls} lượt OCR · {light_reused} mẫu ánh sáng ổn định')
        for i,img in (() if profile in ('dynamic','smart_hybrid','foreground') else grouped()):
            check_cancel(cancel)
            if i<len(samples): continue
            # Exact pixel equality is safe; near-duplicate optimization is deliberately conservative.
            frame_key=batch_keys.get(i)
            changed=(last_key != frame_key) if frame_key is not None else (last is None or not np.array_equal(last,img))
            # In non-precise modes reuse only extremely similar high-contrast edge masks.
            # Periodic rechecks limit the duration of any missed subtle change.
            if not outlined and not hasattr(reader,'batch') and changed and last is not None and profile not in ('precise','adaptive') and score>=.90 and i-last_ocr<max(1,fps//2):
                a=last.astype(np.int16); b=img.astype(np.int16)
                edges_a=np.abs(np.diff(a,axis=1))>=40;edges_b=np.abs(np.diff(b,axis=1))>=40
                union=np.count_nonzero(edges_a|edges_b)
                if union and np.count_nonzero(edges_a^edges_b)/union<.005 and np.mean(np.abs(a-b))<2:
                    changed=False
            if changed or i-last_ocr>=fps*2:
                before=cached_reader.calls
                text,score=(cached_reader.read_key(img,batch_keys[i]) if i in batch_keys else cached_reader(img));calls+=cached_reader.calls-before;last_ocr=i
                if frame_key is not None: last_key=frame_key
                else: last=img.copy()
                text='\n'.join(line.strip() for line in str(text).splitlines() if line.strip())
                score=float(score)
                score=max(0.,min(1.,score)) if math.isfinite(score) else 0.
            key=batch_keys.get(i) if prepaid else None
            if key in prepaid:
                calls+=1; prepaid.remove(key)
            samples.append([i,text,float(score)])
            if i%max(16,fps*10)==0: save()
            if progress and (i % max(1,fps//2)==0 or i+1>=total): progress(min(i+1,total-1),total,f'OCR phụ đề · {calls} lượt OCR')
        if not samples: raise RuntimeError('Không đọc được khung hình video')
        if len(samples) < max(1,total-1):
            raise RuntimeError('Video kết thúc sớm; giữ checkpoint để kiểm tra nguồn')
        check_cancel(cancel)
        if not source_unchanged(source, signature):
            raise RuntimeError('Nguồn video đã thay đổi khi quét OCR')
        save(True)
    except BaseException:
        save();raise
    finally: stream.close()
    if progress: progress(total,total,'OCR hoàn thành')
    return dict(rows=build_cues(samples,fps,duration,language=language),fps=fps,roi=roi,calls=calls,samples=len(samples),checkpoint=str(checkpoint) if checkpoint else None,duration=duration,dynamic_scan=({'light_reused':light_reused,'grid_fps':fps} | ({'foreground_reused':foreground_reused} if profile=='foreground' else {})) if profile in ('dynamic','smart_hybrid','foreground') else None)


def verify_reader(primary, secondary, threshold=.85, *, language=None):
    """Batch only uncertain frames; preserve the same decision policy and order."""
    def clean(value):
        text, score = value
        score=float(score)
        return str(text),max(0.,min(1.,score)) if math.isfinite(score) else 0.
    def wrong_script(text):
        return language in ("chi_sim","chi_tra") and bool(text.strip()) and not _han_count(text) and any(c.isalpha() for c in text)
    def uncertain(value):
        text, score = value
        return not text.strip() or score < threshold or wrong_script(text)
    def combine(value, verification):
        text, score = value
        other, confidence = clean(verification)
        if wrong_script(text) and _han_count(other)>=2 and confidence>=.85:
            return other,min(confidence,.79)
        if wrong_script(text):
            return text,min(score,.49)
        if normal(text) == normal(other) and text.strip():
            return text, min(score, confidence)
        if not text.strip() and other.strip() and confidence >= .90:
            return other, min(confidence, .84)
        return text, min(score, .79) if other.strip() else score
    def read(image):
        value = clean(primary(image))
        return combine(value, secondary(image)) if uncertain(value) else value
    def batch(images, cancel=None):
        check_cancel(cancel)
        if hasattr(primary, 'batch'):
            initial = primary.batch(images, cancel=cancel)
            if len(initial) != len(images):
                raise BatchPageError('Thiếu kết quả OCR chính')
            check_cancel(cancel)
            values = [clean(value) for value in initial]
        else:
            values=[]
            for image in images:
                check_cancel(cancel)
                values.append(clean(primary(image)))
        indices=[i for i,v in enumerate(values) if uncertain(v)]
        if indices:
            check_cancel(cancel)
            if hasattr(secondary,'batch'):
                verified=secondary.batch([images[i] for i in indices],cancel=cancel)
            else:
                verified=[]
                for i in indices:
                    check_cancel(cancel); verified.append(secondary(images[i]))
            if len(verified)!=len(indices): raise BatchPageError('Thiếu kết quả kiểm chứng OCR')
            for i,v in zip(indices,verified): values[i]=combine(values[i],v)
        check_cancel(cancel)
        return values
    read.batch=batch
    return read


def take_batch(stream, limit=24, byte_budget=16*1024*1024):
    """Bound memory by the first frame size (FFmpeg emits a fixed geometry)."""
    from itertools import islice
    first=next(stream,None)
    if first is None: return []
    count=max(1,min(limit,byte_budget//max(1,first[1].nbytes)))
    return [first,*islice(stream,count-1)]


def cached_window(stream, reader, cache, cancel=None):
    """Bounded batching for the refinement pass; preserve every sample index."""
    try:
        while True:
            group = take_batch(stream, limit=24 if hasattr(reader, 'batch') else 1)
            if not group: break
            check_cancel(cancel)
            keys=[cache.key(image) for _,image in group]
            if hasattr(reader, 'batch'):
                cache.prefetch([image for _, image in group], cancel=cancel, keys=keys)
            for (index, image), key in zip(group,keys):
                check_cancel(cancel)
                yield index, *cache.read_key(image,key)
    finally:
        close = getattr(stream, "close", None)
        if close: close()


@coordinated_model
def recognize_visual(source, *, hybrid=False, asr_options=None, progress=None, cancel=None, refine_timing=False, fusion_preference=None, fusion_report=None, recover_missing=False, **kwargs):
    if fusion_preference == "reconstruct":
        if not hybrid or not fusion_report or Path(fusion_report).suffix.lower() != ".json" or Path(fusion_report).resolve() == Path(source).resolve():
            raise ValueError("Hybrid cần đường dẫn báo cáo JSON riêng")
        from .media_integrity import source_signature, source_unchanged
        identity=source_signature(source)
    coarse_end = 350 if hybrid and refine_timing else 500 if hybrid else 750 if refine_timing else 1000
    ocr_end = 500 if hybrid else 1000
    session={}
    from .asr_runtime import phase_progress
    started=time.perf_counter()
    result=extract_video_ocr(source,_session=session,progress=phase_progress(progress, 0, coarse_end, measured=True),cancel=cancel,**kwargs)
    rows=result['rows']
    scan_seconds=time.perf_counter()-started
    phase_started=time.perf_counter()
    if refine_timing and rows:
        from .hybrid_intelligence import boundary_plan
        selected = boundary_plan(rows, result['duration']) if kwargs.get('profile') in ('adaptive','dynamic','smart_hybrid','foreground') else None
        from .ocr_timing import refine_rows
        import numpy as np
        reader=session.get('reader')
        cached_reader=session.get('cache')
        initial_calls=cached_reader.calls if cached_reader is not None else 0
        initial_hits=cached_reader.hits if cached_reader is not None else 0
        reader_loaded_for_refinement=False
        def window(start,length,rate):
            nonlocal reader, cached_reader, reader_loaded_for_refinement
            check_cancel(cancel)
            # A completed timing checkpoint needs neither a model nor video decoding.
            if cached_reader is None:
                reader=kwargs.get('reader')
                if reader is None:
                    reader=rapid_reader(kwargs.get('model_dir')) if kwargs.get('engine')=='rapid' else tesseract_reader(kwargs.get('language','chi_sim+eng'),kwargs.get('model_profile','system'))
                if kwargs.get('crosscheck'):
                    reader=verify_reader(reader,tesseract_reader(kwargs.get('language','chi_sim+eng'),kwargs.get('model_profile','system')),language=kwargs.get('language','chi_sim+eng'))
                cached_reader=ExactFrameCache(reader,capacity=512)
                reader_loaded_for_refinement=True
            stream=prepared_frames(frames(source,result['roi'],rate,cancel,start=start,length=length,native=True),kwargs.get('outlined',False))
            yield from cached_window(stream,reader,cached_reader,cancel)
        rows,stats=refine_rows(rows,result['duration'],result['fps'],window,native_pts=True,selected_boundaries=selected,checkpoint=(result['checkpoint']+'.timing.json') if result['checkpoint'] else None,force_rescan=kwargs.get('force_rescan',False),cancel=cancel,progress=phase_progress(progress, coarse_end, ocr_end, measured=True))
        stats['samples']=stats.pop('calls');stats['calls']=(cached_reader.calls-initial_calls) if cached_reader is not None else 0;stats['cache_hits']=(cached_reader.hits-initial_hits) if cached_reader is not None else 0
        stats['reader_loaded_for_refinement']=reader_loaded_for_refinement
        result['rows']=rows;result['timing_refinement']=stats
    elif refine_timing and progress:
        progress(ocr_end,1000,'OCR · không có mốc cần tinh chỉnh')
    refinement_seconds=time.perf_counter()-phase_started if refine_timing else 0.
    result['quality_warning']=ocr_quality_warning(rows,kwargs.get('language','chi_sim+eng'))
    result['cues']=[Cue(r['start_ms'],r['end_ms'],r['text']) for r in rows]
    phase_started=time.perf_counter()
    if hybrid:
        # Do not retain OCR reader/session while the ASR engine is live.
        session.clear(); reader = cached_reader = None
        from .rapid_model_cache import release as release_ocr
        release_ocr()
        check_cancel(cancel)
        from .subtitle_ai import transcribe_video
        options=dict(asr_options or {})
        if kwargs.get('profile') in ('dynamic','smart_hybrid') and options.get('recognition_mode') in ('adaptive','batch'):
            from .dynamic_visual import visual_hints
            options['visual_regions']=visual_hints(rows)
            options.setdefault('coverage_out',{})
        shared={}
        if options.get('recognition_mode') in ('adaptive','batch','balanced'):
            options['inference_session']=shared
            if kwargs.get('profile')!='foreground': options['visual_evidence']=rows
            options.setdefault('coverage_out',{})
        speech=transcribe_video(source,**options,cancel=cancel,progress=(lambda d,t,s:progress(500+round((400 if recover_missing else 500)*d/max(1,t)),1000,s)) if progress else None)
        if fusion_preference is None:
            result['cues'],links=hybrid_match(rows,speech,cancel=cancel);result['matches']=links
        elif fusion_preference == "reconstruct":
            from .subtitle_reconstruction import reconstruct_visual
            result["cues"], result["fusion_review"] = reconstruct_visual(rows,speech,cancel)
            if recover_missing:
                from .subtitle_recovery import verify
                try:
                    result["fusion_review"]=verify(source,result["fusion_review"],checkpoint_dir=(asr_options or {}).get('checkpoint_dir'),cancel=cancel,**({'inference':shared['director']} if 'director' in shared else {}),progress=(lambda d,t,s:progress(900+round(100*d/max(1,t)),1000,s)) if progress else None)
                except InterruptedError: raise
                except Exception as exc:
                    check_cancel(cancel)
                    result["fusion_review"]["recovery_warnings"]=[str(exc)]
            if 'director' in shared:
                result['fusion_review']['optional_inference']=shared['director'].report
            result['fusion_review']['visual_corroboration']=(options.get('coverage_out') or {}).get('recall_audit',{}).get('visual_corroborated',[])
            from .hybrid_intelligence import hybrid_evidence
            result["fusion_review"]["hybrid_evidence"] = hybrid_evidence(result["fusion_review"])
            from .timing_authority import hybrid_timing
            result["fusion_review"]["timing_authority"] = hybrid_timing(result["fusion_review"])
            if result.get('dynamic_scan') is not None:
                result['fusion_review']['dynamic_scan']=result['dynamic_scan']
                result['fusion_review']['visual_guidance']=(options.get('coverage_out') or {}).get('visual_guidance',{})
            if "timing_refinement" in result:
                result["fusion_review"]["ocr_timing"] = result["timing_refinement"]
            check_cancel(cancel)
            if not source_unchanged(source,identity): raise RuntimeError("Nguồn đã thay đổi")
            atomic_json(fusion_report,result["fusion_review"])
            if progress: progress(1000,1000,"Hybrid · hoàn tất đối chứng")
            result["matches"]={}
            result["fusion_preference"]=fusion_preference
        else:
            from .fusion_review import fuse
            result['cues'],result['fusion_review']=fuse(rows,speech,preference=fusion_preference)
            result['matches']={}
            result['fusion_preference']=fusion_preference
        result['speech_original']=[asdict(c) for c in speech]
    result['performance']={'coarse_seconds':round(scan_seconds,3),'refinement_seconds':round(refinement_seconds,3),'hybrid_seconds':round(time.perf_counter()-phase_started,3) if hybrid else 0.,'total_seconds':round(time.perf_counter()-started,3),'scope':'Wall time of current invocation; may include checkpoint reuse; calls are unique composite OCR frame evaluations.'}
    return result


def region_preview(source, second, *, duration=None):
    if duration is None:
        _,_,duration=probe(source)
    return subprocess.check_output([require_executable('ffmpeg'),'-nostdin','-v','error','-ss',str(min(max(0,second),max(0,duration-.2))),'-noautorotate','-an','-sn','-dn','-i',str(source),'-map','0:v:0','-frames:v','1','-vf','scale=min(1280\\,iw):-2','-f','image2pipe','-vcodec','png','pipe:1'],timeout=30,creationflags=FLAGS)
