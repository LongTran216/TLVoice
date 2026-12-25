"""Source-aware, bounded sample-based encoding for FFmpeg subtitle repair."""
import json
import math
import subprocess
import tempfile
from pathlib import Path
from .runtime_diagnostics import require_executable
from .resource_runtime import cpu_budget
from .media_decode_diagnostics import inspect_log, reject_incomplete_source


def inspect(source):
    return json.loads(subprocess.check_output([require_executable('ffprobe'), '-v','error','-show_streams','-show_format','-of','json',str(source)], timeout=45, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0)))


def choose_encoding(source, vf, mode='auto', cancel=None, progress=None, *, source_info=None):
    if mode not in ('auto','quality','balanced','compact','compat'):
        raise ValueError('Chế độ mã hóa không hợp lệ')
    if cancel is not None and cancel.is_set(): raise InterruptedError("Đã hủy xử lý video")
    info=source_info if source_info is not None else inspect(source)
    v=next((s for s in info.get('streams', []) if s.get('codec_type')=='video'), None)
    if v is None: raise ValueError('Nguồn không có track video')
    if cancel is not None and cancel.is_set(): raise InterruptedError('Đã hủy xử lý video')
    ffmpeg = require_executable('ffmpeg')
    enc=subprocess.check_output([ffmpeg,'-hide_banner','-encoders'],stderr=subprocess.STDOUT,timeout=20, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0)).decode(errors='replace')
    if cancel is not None and cancel.is_set(): raise InterruptedError('Đã hủy xử lý video')
    codec='libx265' if mode=='compact' and 'libx265 ' in enc else 'libx264'
    if codec=='libx264' and 'libx264 ' not in enc and mode!='compat' and 'libx265 ' in enc:
        codec='libx265'
    if codec=='libx264' and 'libx264 ' not in enc:
        raise RuntimeError('FFmpeg thiếu encoder H.264/H.265')
    # Avoid silently reducing HDR / high-bit-depth / chroma formats.
    pix=v.get('pix_fmt','yuv420p')
    args=['-c:v',codec,'-preset','medium' if mode=='quality' else 'fast','-pix_fmt',pix]
    for key,flag in [('color_space','-colorspace'),('color_transfer','-color_trc'),('color_primaries','-color_primaries'),('color_range','-color_range')]:
        if v.get(key) not in (None,'unknown','unspecified','reserved'):
            args += [flag,v[key]]
    threads = cpu_budget()
    if codec=='libx265': args += ['-threads',str(threads),'-x265-params',f'pools={threads}:frame-threads={min(2,threads)}']
    else: args += ['-threads',str(threads)]
    crf={'auto':22,'quality':18,'balanced':23,'compact':27,'compat':20}[mode] - (2 if codec=='libx264' and mode!='compat' else 0)
    # Unknown, nonfinite or malformed metadata must not trigger sample encoding.
    try:
        duration = float((info.get('format') or {}).get('duration') or 0)
        if not math.isfinite(duration) or duration <= 0:
            duration = 0
    except (ValueError, TypeError, OverflowError):
        duration = 0
    try:
        bitrate = int(v.get('bit_rate') or 0)
    except (ValueError, TypeError, OverflowError):
        bitrate = 0
    if mode=='auto' and duration>0 and bitrate>0:
        length=min(2.,duration/3)
        offsets = tuple(dict.fromkeys(min(duration-length, duration*fraction) for fraction in (.25,.75)))
        if progress: progress(0,100,'Đang thử mã hóa các đoạn đại diện…')
        with tempfile.TemporaryDirectory(prefix='vnvoice_encode_') as td:
            for candidate in (crf,crf+2):
                sizes=[]
                for index, offset in enumerate(offsets):
                    if cancel is not None and cancel.is_set(): raise InterruptedError('Đã hủy xử lý video')
                    out=Path(td)/f'sample-{candidate}-{index}.mkv'
                    cmd=[ffmpeg,'-v','error','-nostdin','-y','-ss',str(offset),'-i',str(source),'-t',str(length),'-map','0:v:0','-an','-sn','-filter_threads',str(threads),'-vf',vf,*args,'-crf',str(candidate),str(out)]
                    with tempfile.TemporaryFile() as err:
                        p=subprocess.Popen(cmd,stdout=subprocess.DEVNULL,stderr=err,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
                        try:
                            import time
                            deadline=time.monotonic()+90
                            while p.poll() is None:
                                if cancel is not None and cancel.is_set(): raise InterruptedError('Đã hủy xử lý video')
                                if time.monotonic()>deadline: raise RuntimeError('Mã hóa thử quá thời gian')
                                time.sleep(.1)
                            def check_cancel():
                                if cancel is not None and cancel.is_set():
                                    raise InterruptedError('Đã hủy xử lý video')
                            diagnostic = inspect_log(err, check_cancel)
                            reject_incomplete_source(diagnostic)
                            if p.returncode:
                                raise RuntimeError('Mã hóa thử thất bại: '+diagnostic[-1500:])
                        finally:
                            if p.poll() is None: p.kill(); p.wait()
                    if cancel is not None and cancel.is_set(): raise InterruptedError('Đã hủy xử lý video')
                    if not out.is_file() or out.stat().st_size == 0:
                        raise RuntimeError('Mã hóa thử không tạo được dữ liệu video')
                    sizes.append(out.stat().st_size)
                crf=candidate
                if sum(sizes)*8/(length*len(sizes))<=bitrate*1.05: break
    if cancel is not None and cancel.is_set(): raise InterruptedError('Đã hủy xử lý video')
    return args+['-crf',str(crf)]
