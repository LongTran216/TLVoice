"""Optional offline OCR-assisted subtitle removal, CPU-first.

Pytesseract requires a locally installed Tesseract executable and language data.
OpenCV inpainting is spatial, not temporal/neural video inpainting.
"""
from __future__ import annotations
import json
import subprocess
from pathlib import Path


def find_subtitle_boxes(frame, *, languages='chi_sim+eng', min_confidence=45,
                        bottom_fraction=.42, tesseract_cmd=None, psm=None):
    """Return OCR boxes in original frame coordinates, limited to bottom portion."""
    if not 0 < bottom_fraction <= 1:
        raise ValueError('bottom_fraction phải trong khoảng (0,1]')
    try:
        import cv2
        import pytesseract
        from pytesseract import Output
    except ImportError as exc:
        raise RuntimeError('Cần cài opencv-python và pytesseract để dùng OCR') from exc
    from .tesseract_runtime import configure_pytesseract
    tesseract_cmd = configure_pytesseract(languages=languages, configured=tesseract_cmd)
    h, w = frame.shape[:2]
    y0 = int(h * (1-bottom_fraction))
    cropped = frame[y0:]
    data = pytesseract.image_to_data(cropped, lang=languages, output_type=Output.DICT, config=f"--psm {psm}" if psm else "", timeout=15)
    boxes = []
    for i, value in enumerate(data['text']):
        if not str(value).strip():
            continue
        try:
            confidence = float(data['conf'][i])
        except (ValueError, TypeError):
            continue
        if confidence < min_confidence:
            continue
        x, y = int(data['left'][i]), int(data['top'][i])+y0
        bw, bh = int(data['width'][i]), int(data['height'][i])
        if bw > 0 and bh > 0:
            boxes.append((x,y,bw,bh))
    return boxes


def make_mask(shape, boxes, *, padding=7):
    import numpy as np
    h,w = shape[:2]
    mask = np.zeros((h,w), dtype=np.uint8)
    for x,y,bw,bh in boxes:
        x0,y0=max(0,x-padding),max(0,y-padding)
        x1,y1=min(w,x+bw+padding),min(h,y+bh+padding)
        if x1 > x0 and y1 > y0:
            mask[y0:y1,x0:x1]=255
    return mask


def remove_hard_subtitles_cpu(source, destination, *, languages='chi_sim+eng',
                              bottom_fraction=.35, padding=6, on_progress=None,
                              cancel=None, tesseract_cmd=None):
    """OCR each frame, OpenCV Telea inpaint, mux original audio via FFmpeg.

    Memory bounded to a few frames. Requires ffmpeg, ffprobe, cv2, pytesseract,
    and a locally installed Tesseract with matching language packs.
    """
    import os
    import tempfile
    import cv2
    from .runtime_diagnostics import require_executable
    src,dst=Path(source),Path(destination)
    if not src.is_file(): raise FileNotFoundError(src)
    if src.resolve()==dst.resolve(): raise ValueError('Không ghi đè video gốc')
    if dst.suffix.lower() not in ('.mp4','.mkv','.mov'):
        raise ValueError('Đầu ra phải là MP4, MKV hoặc MOV')
    from .subtitle_removal import probe_source
    info=probe_source(src)
    stream=next((s for s in info['streams'] if s.get('codec_type')=='video'),None)
    if stream is None: raise ValueError('Không có luồng video')
    fps_probe=subprocess.run([require_executable('ffprobe'),'-v','error','-select_streams','v:0',
                              '-show_entries','stream=avg_frame_rate','-of','default=nw=1:nk=1',str(src)],
                              capture_output=True,text=True,timeout=30,check=True, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0)).stdout.strip()
    from fractions import Fraction
    fps=float(Fraction(fps_probe))
    if fps <= 0: raise ValueError('FPS không hợp lệ')
    cap=cv2.VideoCapture(str(src))
    if not cap.isOpened(): raise RuntimeError('OpenCV không đọc được video')
    total=int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    dst.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='vnvoice_remove_') as td:
        silent=Path(td)/'silent.mp4'
        writer=None
        count=0
        try:
            while True:
                if cancel is not None and cancel.is_set():
                    raise RuntimeError('Đã hủy tác vụ')
                ok,frame=cap.read()
                if not ok: break
                if writer is None:
                    h,w=frame.shape[:2]
                    writer=cv2.VideoWriter(str(silent),cv2.VideoWriter_fourcc(*'mp4v'),fps,(w,h))
                    if not writer.isOpened(): raise RuntimeError('Không thể khởi tạo video writer')
                boxes=find_subtitle_boxes(frame,languages=languages,
                     bottom_fraction=bottom_fraction,tesseract_cmd=tesseract_cmd)
                if boxes:
                    mask=make_mask(frame.shape,boxes,padding=padding)
                    frame=cv2.inpaint(frame,mask,3,cv2.INPAINT_TELEA)
                writer.write(frame)
                count+=1
                if on_progress and count%25==0:
                    on_progress(count,total)
        finally:
            cap.release()
            if writer is not None: writer.release()
        if not count: raise RuntimeError('Không đọc được khung hình')
        temp_output=Path(td)/('result'+dst.suffix)
        cmd=[require_executable('ffmpeg'),'-hide_banner','-nostdin','-y','-i',str(silent),'-i',str(src),
             '-map','0:v:0','-map','1:a?','-sn','-dn','-c:v','libx264','-crf','19','-preset','medium',
             '-c:a','copy','-shortest',str(temp_output)]
        result=subprocess.run(cmd,capture_output=True,text=True, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        if result.returncode or not temp_output.exists():
            raise RuntimeError('FFmpeg mux lỗi: '+result.stderr[-2000:])
        os.replace(temp_output,dst)
    if on_progress: on_progress(count,total)
    return dst
