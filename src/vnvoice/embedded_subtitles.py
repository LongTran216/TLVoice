"""Explicit extraction of text subtitle streams without video decoding or OCR."""
import json
import subprocess
import time
from pathlib import Path
from .runtime_diagnostics import require_executable
from .video_ocr import check_cancel, FLAGS
from .video_tools import parse_srt

TEXT_CODECS = {'subrip','ass','ssa','mov_text','webvtt','text'}


def _run(cmd, cancel=None, timeout=120):
    deadline=time.monotonic()+timeout
    with subprocess.Popen(cmd,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=FLAGS) as proc:
        try:
            while True:
                check_cancel(cancel)
                if time.monotonic()>=deadline: raise TimeoutError('Trích phụ đề mềm quá thời gian chờ')
                try: out,err=proc.communicate(timeout=.25);break
                except subprocess.TimeoutExpired: pass
            if proc.returncode: raise RuntimeError(err.decode('utf-8','replace')[-500:])
            check_cancel(cancel)
            return out
        finally:
            if proc.poll() is None:proc.kill();proc.communicate()


def list_text_streams(source, *, cancel=None, progress=None):
    raw=_run([require_executable('ffprobe'),'-v','error','-select_streams','s','-show_streams','-of','json',str(source)],cancel,30)
    streams=[]
    for item in json.loads(raw).get('streams',[]):
        if item.get('codec_name') in TEXT_CODECS:
            tags=item.get('tags',{})
            streams.append(dict(index=int(item['index']),codec=item['codec_name'],language=tags.get('language','und'),title=tags.get('title','')))
    if progress:progress(1,1,'Kiểm tra luồng phụ đề')
    return streams


def extract_text_stream(source, index, *, cancel=None, progress=None):
    if index not in {s['index'] for s in list_text_streams(source,cancel=cancel)}:
        raise ValueError('Luồng phụ đề văn bản không còn hợp lệ')
    raw=_run([require_executable('ffmpeg'),'-nostdin','-v','error','-i',str(source),'-map',f'0:{index}','-c:s','srt','-f','srt','pipe:1'],cancel)
    cues=parse_srt(raw.decode('utf-8-sig'))
    if not cues:raise ValueError('Luồng phụ đề không có câu hợp lệ')
    if progress:progress(1,1,'Đã trích phụ đề mềm')
    return cues
