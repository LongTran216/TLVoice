"""Strict dependency and Qt startup smoke check; no model downloads."""
import subprocess, sys, os
from pathlib import Path
checks=[('CPU torch','import torch; assert torch.version.cuda is None, torch.version.cuda'),('Core imports','import vnvoice, numpy, soundfile, psutil, fastapi'),('TTS','import vieneu'),('ASR','import faster_whisper, stable_whisper'),('Sherpa','from vnvoice.speaker_diarization import verify_engine; verify_engine("sherpa_onnx")'),('Qt timeline','from PySide6.QtWidgets import QApplication; from vnvoice.pro_timeline import ProTimeline; app=QApplication([]); w=ProTimeline(); w.resize(800,200); w.show(); app.processEvents(); assert not w.grab().isNull()')]
failed=[]
for label,code in checks:
    try: subprocess.run([sys.executable,'-c',code],check=True,timeout=120,env={**os.environ,'QT_QPA_PLATFORM':'offscreen'}); print(label,'OK',flush=True)
    except (OSError,subprocess.SubprocessError) as exc: failed.append(label); print(label,exc,flush=True)
# RC92: a timeline-only test cannot catch exceptions in MainWindow construction.
for safe in (False, True):
    label = 'Qt MainWindow safe' if safe else 'Qt MainWindow normal'
    env = {**os.environ, 'QT_QPA_PLATFORM': 'offscreen', 'VNVOICE_SAFE_START': '1' if safe else '0'}
    try:
        subprocess.run([sys.executable, str(Path(__file__).with_name('verify_gui_startup.py'))],
                       check=True, timeout=180, env=env)
        print(label, 'OK', flush=True)
    except (OSError, subprocess.SubprocessError) as exc:
        failed.append(label); print(label, exc, flush=True)
from vnvoice.runtime_diagnostics import configure_ffmpeg, require_executable
configure_ffmpeg()
for tool in ('ffmpeg','ffprobe'):
    try: subprocess.run([require_executable(tool),'-version'],check=True,timeout=15,stdout=subprocess.DEVNULL)
    except (OSError,RuntimeError,subprocess.SubprocessError): failed.append(tool)
from vnvoice.sherpa_models import missing, model_root
absent=missing()
print('Sherpa model directory:',model_root(),'; missing:',absent or 'none',flush=True)
if absent: print('Run INSTALL_MODELS.bat --model sherpa before diarization.',flush=True)
print('Failed:',failed,'; model inference not tested')
sys.exit(bool(failed))
