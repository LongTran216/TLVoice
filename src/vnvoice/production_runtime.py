"""Production resource controls and verified encoder selection."""
import os, subprocess, tempfile, json
from pathlib import Path
from .runtime_diagnostics import require_executable
from .resource_runtime import cpu_budget

class ProjectLock:
    def __init__(self,path): self.path=Path(path); self.handle=None
    def acquire(self):
        if self.handle is not None:
            raise RuntimeError('Khóa dự án đã được giữ bởi đối tượng này')
        self.handle=self.path.open('a+b')
        try:
            self.handle.seek(0, os.SEEK_END)
            if self.handle.tell() == 0:
                self.handle.write(b'0'); self.handle.flush()
            self.handle.seek(0)
            if os.name=='nt':
                import msvcrt
                msvcrt.locking(self.handle.fileno(),msvcrt.LK_NBLCK,1)
            else:
                import fcntl
                fcntl.flock(self.handle,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BaseException as exc:
            self.handle.close(); self.handle=None
            if not isinstance(exc, OSError):
                raise
            raise RuntimeError('Dự án đang chạy ở tiến trình khác') from exc
    def release(self):
        if self.handle: self.handle.close(); self.handle=None

def encoder_candidates(mode='balanced', hardware=True):
    crf={'quality':18,'balanced':22,'compact':27,'compat':20,'auto':22}[mode]
    if hardware:
        for codec,opts in [('h264_qsv',['-global_quality',str(crf)]),('h264_amf',['-rc','cqp','-qp_i',str(crf),'-qp_p',str(crf)]),('h264_nvenc',['-rc','vbr','-cq',str(crf)])]:
            args=['-c:v',codec,*opts,'-pix_fmt','yuv420p']
            try:
                result=subprocess.run([require_executable('ffmpeg'),'-v','error','-f','lavfi','-i','color=s=320x240:r=25','-frames:v','8',*args,'-f','null','-'],capture_output=True,timeout=12,creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
                if result.returncode==0: yield args
            except (OSError,subprocess.TimeoutExpired): pass
    yield ['-c:v','libx264','-preset','fast','-crf',str(crf),'-threads',str(cpu_budget())]

def release_tts():
    import gc, sys
    from .resource_runtime import MODEL_LOCK
    with MODEL_LOCK:
        idle = sys.modules.get(__package__ + '.tts_idle')
        released = idle.release() if idle is not None else False
        service = sys.modules.get(__package__ + '.service')
        engine = getattr(service, 'engine', None)
        if engine is not None and getattr(engine, "_tts", None) is not None:
            from . import tts_idle
            released = tts_idle.release(engine) or released
        if released: gc.collect()
