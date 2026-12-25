"""CPU-friendly sampled OCR subtitle removal. No OCR on every video frame."""
from __future__ import annotations
from pathlib import Path
from fractions import Fraction
import os
import subprocess
import tempfile
from .exact_visual_cache import ExactVisualCache


def _cancelled(cancel):
    if cancel is not None and cancel.is_set():
        raise RuntimeError('Đã hủy tác vụ')


def _ocr_boxes(frame, roi, language, tesseract_cmd=None, pro=False):
    import cv2
    from .smart_subtitle_removal import find_subtitle_boxes
    h, w = frame.shape[:2]
    x,y,bw,bh = roi
    x,y = max(0,x),max(0,y)
    bw,bh = min(bw,w-x),min(bh,h-y)
    if bw <= 0 or bh <= 0: return []
    crop=frame[y:y+bh,x:x+bw]
    # Keep OCR relatively cheap for full-HD and 4K video.
    scale=min(2.0,1600/max(crop.shape[1],1)) if pro else min(1.0,960/max(crop.shape[1],1))
    if scale != 1:
        crop=cv2.resize(crop,None,fx=scale,fy=scale,interpolation=cv2.INTER_CUBIC if scale>1 else cv2.INTER_AREA)
    boxes=find_subtitle_boxes(crop,languages=language,bottom_fraction=1.0,
                              tesseract_cmd=tesseract_cmd,min_confidence=25 if pro else 45, psm=6 if pro else None)
    return [(max(0,x+round(bx/scale)),max(0,y+round(by/scale)),
             max(1,round(ww/scale)),max(1,round(hh/scale))) for bx,by,ww,hh in boxes]


def _probe_fps(src):
    from .runtime_diagnostics import require_executable
    p=subprocess.run([require_executable('ffprobe'),'-v','error','-select_streams','v:0',
      '-show_entries','stream=avg_frame_rate','-of','default=nw=1:nk=1',str(src)],
      capture_output=True,text=True,timeout=30,check=True, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    fps=float(Fraction(p.stdout.strip()))
    if not 0 < fps <= 240: raise ValueError('FPS video không hợp lệ')
    return fps


def _fps_from_timing(timing):
    """Reuse the source probe; keep the existing nominal/average FPS guard."""
    fps=float(Fraction(timing['avg_frame_rate']))
    if not 0 < fps <= 240: raise ValueError('FPS video không hợp lệ')
    try:
        nominal=Fraction(timing['r_frame_rate'])
        if abs(fps-float(nominal))/max(fps,1) > .01:
            raise ValueError('Video có FPS biến thiên: hãy chuyển sang CFR trước khi xử lý')
    except (KeyError, ZeroDivisionError):
        pass
    return fps


def _validate_output(path):
    from .runtime_diagnostics import require_executable
    p=subprocess.run([require_executable('ffprobe'),'-v','error','-show_entries',
      'stream=codec_type','-of','default=nw=1:nk=1',str(path)],
      capture_output=True,text=True,timeout=30, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    if p.returncode or 'video' not in p.stdout.splitlines():
        raise RuntimeError('Video xuất không vượt qua kiểm tra ffprobe: '+p.stderr[-500:])
    if not path.is_file() or path.stat().st_size < 1024:
        raise RuntimeError('Video đầu ra rỗng hoặc quá nhỏ')


def _roi_change(previous, current, roi, *, threshold=13.0):
    """Cheap scene/subtitle-change signal; no OCR needed for stable frames."""
    import cv2
    x, y, w, h = roi
    def small(frame):
        gray = cv2.cvtColor(frame[y:y+h, x:x+w], cv2.COLOR_BGR2GRAY)
        return cv2.resize(gray, (min(192, w), min(64, h)), interpolation=cv2.INTER_AREA)
    if previous is None:
        return True
    return float(cv2.absdiff(previous, small(current)).mean()) >= threshold


def _roi_thumbnail(frame, roi):
    import cv2
    x, y, w, h = roi
    # Keep chroma: equal-luminance glyph changes are invisible in grayscale.
    return cv2.resize(frame[y:y+h, x:x+w], (min(192, w), min(64, h)), interpolation=cv2.INTER_AREA)


def _thumbnail_changed(reference, current, threshold):
    """Detect both broad scene changes and localized text changes.

    Area-average absolute differences in roughly 8px tiles; a higher local
    threshold avoids treating small global luminance shifts as a new signal.
    """
    import cv2
    if reference.shape != current.shape:
        return True
    delta=cv2.absdiff(reference,current)
    if delta.ndim == 3:
        delta=delta.max(axis=2)
    if float(delta.mean()) >= threshold:
        return True
    h,w=delta.shape[:2]
    tiles=cv2.resize(delta.astype('float32'), (max(1,w//8),max(1,h//8)), interpolation=cv2.INTER_AREA)
    return float(tiles.max()) >= max(18.0,2.0*threshold)


class SubtitleBoxTracker:
    """Export-local OCR evidence. Exact BGR reuse; never reuse stale boxes
    while a detected visual change awaits the next permitted refresh."""
    def __init__(self, roi, interval, min_refresh, *, threshold, max_bytes=8*1024*1024):
        self.roi=tuple(roi)
        self.interval=max(1,int(interval))
        self.min_refresh=max(1,int(min_refresh))
        self.threshold=float(threshold)
        self.max_bytes=max(0,int(max_bytes))
        self.last_ocr=-self.interval
        self.previous=None
        self.anchor=None
        self.pending=False
        self._cache=ExactVisualCache(self.max_bytes)
        self.boxes=()
        self.calls=0
        self.hits=0
        self.withheld=0

    @property
    def entry(self):
        latest=self._cache.latest
        return latest[1] if latest else None

    def update(self, frame, index, read_boxes):
        thumbnail=_roi_thumbnail(frame,self.roi)
        for reference in (self.previous,self.anchor):
            if reference is not None and _thumbnail_changed(reference,thumbnail,self.threshold):
                self.pending=True
        self.previous=thumbnail
        due=index-self.last_ocr>=self.interval or (self.pending and index-self.last_ocr>=self.min_refresh)
        if due or self.pending:
            x,y,w,h=self.roi
            crop=frame[y:y+h,x:x+w]
            key=(self.roi,frame.shape,frame.dtype.str)
            cached=self._cache.get(key,crop)
            if cached is not None:
                self.boxes=cached
                self.hits+=1
                # Exact evidence can restore a returning frame immediately;
                # do not postpone a future real OCR by an early cache hit.
                if due:
                    self.last_ocr=index
                self.anchor=thumbnail.copy()
                self.pending=False
            elif due:
                self.boxes=tuple(tuple(box) for box in read_boxes(frame))
                self.calls+=1
                self._cache.put(key,crop,self.boxes)
                self.anchor=thumbnail.copy()
                self.last_ocr=index
                self.pending=False
        if self.pending:
            self.withheld+=1
            return []
        return list(self.boxes)


class BalancedRepairCache:
    """Exact recent crops and repaired results, bounded in bytes per export."""
    def __init__(self, max_bytes=8*1024*1024):
        self.max_bytes=max_bytes
        self._cache=ExactVisualCache(max_bytes)

    @property
    def entry(self):
        latest=self._cache.latest
        return latest[:3] if latest else None

    def apply(self, crop, key, repair):
        if crop.nbytes*2 > self.max_bytes:
            return repair()
        result=self._cache.get(key,crop)
        if result is not None:
            return result.copy()
        result=repair()
        if crop.nbytes+result.nbytes<=self.max_bytes:
            self._cache.put(key,crop,result.copy(),extra_bytes=result.nbytes)
        return result


def repair_balanced_frame(frame, boxes, padding=5, *, cache=None):
    """Shared preview/export repair; retain unmasked context for Telea."""
    import cv2
    from .smart_subtitle_removal import make_mask
    h,w=frame.shape[:2]
    boxes=[(int(x),int(y),int(bw),int(bh)) for x,y,bw,bh in boxes
           if bw>0 and bh>0 and x+bw+padding>0 and y+bh+padding>0
           and x-padding<w and y-padding<h]
    if not boxes: return frame
    margin=padding+12
    x0=max(0,min(x for x,y,bw,bh in boxes)-margin)
    y0=max(0,min(y for x,y,bw,bh in boxes)-margin)
    x1=min(w,max(x+bw for x,y,bw,bh in boxes)+margin)
    y1=min(h,max(y+bh for x,y,bw,bh in boxes)+margin)
    crop=frame[y0:y1,x0:x1]
    local_boxes=tuple((x-x0,y-y0,bw,bh) for x,y,bw,bh in boxes)
    def repair():
        mask=make_mask(crop.shape,local_boxes,padding=padding)
        if not mask.any() or mask.all(): return crop
        return cv2.inpaint(crop,mask,3,cv2.INPAINT_TELEA)
    key=(crop.shape,crop.dtype.str,padding,local_boxes)
    frame[y0:y1,x0:x1]=cache.apply(crop,key,repair) if cache is not None else repair()
    return frame


def remove_balanced(source, destination, *, region=None, languages='chi_sim+eng',
                    sample_interval=2.0, padding=5, on_progress=None, cancel=None,
                    tesseract_cmd=None, pro=False, motion_aware=True):
    """CPU-balanced OCR with change-triggered refresh and single-pass FFmpeg encoding.

    CFR input only: OpenCV's frame reader does not preserve VFR presentation timestamps.
    Output is installed atomically after ffprobe validation. No intermediate lossy MP4.
    """
    import cv2
    import pytesseract
    import time
    from .runtime_diagnostics import require_executable
    from .smart_subtitle_removal import make_mask
    from .media_integrity import source_signature, source_unchanged, probe_video
    _cancelled(cancel)
    src, dst = Path(source), Path(destination)
    if not src.is_file(): raise FileNotFoundError(src)
    if src.resolve() == dst.resolve(): raise ValueError('Không được ghi đè video gốc')
    if dst.suffix.lower() not in ('.mp4', '.mkv', '.mov'):
        raise ValueError('Đầu ra phải là MP4, MKV hoặc MOV')
    if not dst.parent.is_dir(): raise FileNotFoundError(dst.parent)
    if not 0.5 <= sample_interval <= 30: raise ValueError('sample_interval không hợp lệ')
    from .tesseract_runtime import configure_pytesseract
    tesseract_cmd = configure_pytesseract(languages=languages, configured=tesseract_cmd)
    try: pytesseract.get_tesseract_version()
    except Exception as exc: raise RuntimeError('Thiếu Tesseract OCR. Cài Tesseract hoặc cấu hình PATH.') from exc
    installed = set(pytesseract.get_languages(config=''))
    missing = set(languages.split('+')) - installed
    if missing: raise RuntimeError('Tesseract thiếu dữ liệu ngôn ngữ: '+', '.join(sorted(missing)))
    stamp=source_signature(src)
    source_info=probe_video(src)
    fps = _fps_from_timing(source_info['video_timing'])
    cap = cv2.VideoCapture(str(src))
    if not cap.isOpened(): raise RuntimeError('Không thể mở video nguồn')
    total = max(0, int(cap.get(cv2.CAP_PROP_FRAME_COUNT)))
    ok, first = cap.read()
    if not ok: cap.release(); raise RuntimeError('Không đọc được khung hình')
    h, w = first.shape[:2]
    roi = region or (0, int(h*.60), w, h-int(h*.60))
    x,y,bw,bh = map(int, roi)
    x=max(0,min(x,w-1)); y=max(0,min(y,h-1)); bw=min(bw,w-x); bh=min(bh,h-y)
    if bw <= 0 or bh <= 0: cap.release(); raise ValueError('Vùng phụ đề không hợp lệ')
    roi = (x,y,bw,bh)
    interval = max(1, round(fps*sample_interval))
    min_refresh = max(1, round(fps*.30))
    if on_progress: on_progress(0,max(total,1),'Phân tích vùng phụ đề')
    count=0; repaired_count=0
    try:
        with tempfile.TemporaryDirectory(prefix='vnvoice_balanced_',dir=str(dst.parent)) as td:
            temp = Path(td)/('validated'+dst.suffix)
            error_log = Path(td)/'ffmpeg_error.log'
            cmd = [require_executable('ffmpeg'),'-hide_banner','-loglevel','error','-nostdin','-y',
                '-f','rawvideo','-pix_fmt','bgr24','-s',f'{w}x{h}','-r',f'{fps:.8f}',
                '-i','pipe:0','-i',str(src),'-map','0:v:0','-map','1:a?', '-sn','-dn',
                '-c:v','libx264','-preset','veryfast','-crf','19','-pix_fmt','yuv420p',
                '-c:a','copy','-shortest',str(temp)]
            tracker=SubtitleBoxTracker(roi,interval,min_refresh,threshold=5.0 if pro else 13.0)
            balanced_cache=BalancedRepairCache() if not pro else None
            if pro:
                from .removal_pro import VisualBoxCache, ProPatchCache, repair_checked
                visual_cache=VisualBoxCache()
                patch_cache=ProPatchCache()
                from .motion_background import MotionBackground
                motion=MotionBackground() if motion_aware else None
            with open(error_log,'wb') as errors:
                proc=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=errors, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
                try:
                    while True:
                        _cancelled(cancel)
                        if count == 0: frame=first
                        else:
                            ok,frame=cap.read()
                            if not ok: break
                        boxes=tracker.update(frame,count,lambda current: _ocr_boxes(current,roi,languages,tesseract_cmd,pro=pro))
                        if pro:
                            frame,modified=repair_checked(frame,boxes,roi,padding,inplace=True,visual_cache=visual_cache,patch_cache=patch_cache,motion=motion)
                            repaired_count+=int(modified)
                        elif boxes:
                            frame=repair_balanced_frame(frame,boxes,padding,cache=balanced_cache)
                        if proc.poll() is not None:
                            raise RuntimeError('FFmpeg dừng trước khi ghi hết video')
                        try: proc.stdin.write(frame.tobytes())
                        except (BrokenPipeError, OSError) as exc:
                            raise RuntimeError('Không thể truyền khung hình tới FFmpeg') from exc
                        count+=1
                        if on_progress and (count%max(1,round(fps))==0 or (total and count>=total)):
                            on_progress(count,max(total,count),'Xóa phụ đề · OCR thích ứng · mã hóa')
                    proc.stdin.close()
                    while proc.poll() is None:
                        _cancelled(cancel)
                        time.sleep(.1)
                    if proc.returncode:
                        raise RuntimeError('FFmpeg thất bại: '+error_log.read_text(errors='replace')[-1200:])
                except BaseException:
                    if proc.stdin and not proc.stdin.closed: proc.stdin.close()
                    if proc.poll() is None:
                        proc.terminate()
                        try: proc.wait(timeout=3)
                        except subprocess.TimeoutExpired: proc.kill(); proc.wait()
                    raise
            if not count: raise RuntimeError('Không có khung hình được xử lý')
            _cancelled(cancel)
            if on_progress:
                repair_stats=f' · tái dùng phục hồi {patch_cache.hits}' if pro else ''
                if pro and motion is not None:
                    repair_stats+=f' · bù chuyển động {motion.accepted}/{motion.attempts} ({motion.pixels} pixel; khung xa {motion.older_frames}, {motion.older_pixels} pixel)'
                on_progress(count,max(total,count),f'Xác minh đầu ra · OCR {tracker.calls} · tái dùng {tracker.hits} · hoãn hộp cũ {tracker.withheld}'+repair_stats)
            if pro and not repaired_count: raise RuntimeError('Không phát hiện hoặc xóa được phụ đề trên video; không ghi đè đầu ra.')
            from .media_decode_diagnostics import inspect_log, reject_incomplete_source
            with error_log.open('rb') as log:
                reject_incomplete_source(inspect_log(log,lambda: _cancelled(cancel)))
            if not temp.is_file() or temp.stat().st_size < 1024:
                raise RuntimeError('Video đầu ra rỗng hoặc quá nhỏ')
            evidence=probe_video(temp)
            if (evidence['width'], evidence['height']) != (w,h) or evidence['subtitle_streams']:
                raise RuntimeError('Video đầu ra sai kích thước hoặc còn track phụ đề.')
            if evidence["audio_streams"] != source_info["audio_streams"] or abs(evidence["duration"]-source_info["duration"]) > max(.25,2/fps):
                raise RuntimeError("Video đầu ra sai thời lượng hoặc thiếu track audio.")
            _cancelled(cancel)
            if not source_unchanged(src,stamp): raise RuntimeError("Video nguồn đã thay đổi.")
            os.replace(temp,dst)
    finally:
        cap.release()
    if on_progress: on_progress(max(total,count),max(total,count),'Đã xác minh video đầu ra')
    return dst

def preview_balanced_frame(source, *, second=0, region=None, languages='chi_sim+eng',
                           tesseract_cmd=None, pro=False):
    """Return original and processed BGR arrays for side-by-side UI preview."""
    import cv2
    from .smart_subtitle_removal import make_mask
    cap=cv2.VideoCapture(str(source))
    try:
        cap.set(cv2.CAP_PROP_POS_MSEC,max(0,float(second))*1000)
        ok,frame=cap.read()
        if not ok: raise RuntimeError('Không lấy được khung hình xem thử')
    finally:cap.release()
    h,w=frame.shape[:2]
    roi=region or (0,int(h*.60),w,h-int(h*.60))
    boxes=_ocr_boxes(frame,roi,languages,tesseract_cmd,pro=pro)
    if pro:
        from .removal_pro import repair_checked
        result,modified=repair_checked(frame,boxes,roi)
        return frame,result,int(modified)
    else:
        result=repair_balanced_frame(frame.copy(),boxes)
    return frame,result,len(boxes)
