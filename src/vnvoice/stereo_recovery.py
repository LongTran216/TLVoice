"""Optional stereo evidence; never replace original mono or invent timing."""
import subprocess
import tempfile
import wave
from pathlib import Path


def prepare_stereo(source, mono, target, cancel=None):
    from .runtime_diagnostics import require_executable
    def run(args, output):
        with tempfile.TemporaryFile() as log:
            p = subprocess.Popen(args, stdout=output, stderr=log, creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            try:
                while True:
                    if cancel is not None and cancel.is_set(): raise InterruptedError('Đã hủy phân tích stereo')
                    try: code=p.wait(timeout=.15); break
                    except subprocess.TimeoutExpired: pass
                if code: raise RuntimeError('Không thể đọc stereo')
            finally:
                if p.poll() is None: p.kill(); p.wait()
    with tempfile.TemporaryFile() as result:
        run([require_executable('ffprobe'),'-v','error','-select_streams','a:0','-show_entries','stream=channels','-of','csv=p=0',str(source)],result)
        result.seek(0)
        if result.read(128).strip()!=b'2': return None
    run([require_executable('ffmpeg'),'-nostdin','-v','error','-xerror','-y','-i',str(source),'-map','0:a:0','-vn','-sn','-dn','-af','aresample=16000:async=1:first_pts=0','-ac','2','-ar','16000','-c:a','pcm_s16le',str(target)],subprocess.DEVNULL)
    with wave.open(str(mono),'rb') as a, wave.open(str(target),'rb') as b:
        if (b.getnchannels(),b.getsampwidth(),b.getframerate(),b.getnframes())!=(2,2,16000,a.getnframes()): raise ValueError('Stereo không cùng timebase PCM')
    return Path(target)
