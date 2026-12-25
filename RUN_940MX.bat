@echo off
setlocal
set "PYTHONUTF8=1"
set "OMP_NUM_THREADS=2"
set "MKL_NUM_THREADS=2"
set "OPENBLAS_NUM_THREADS=2"
set "NUMEXPR_NUM_THREADS=2"
set "BLIS_NUM_THREADS=2"
set "TOKENIZERS_PARALLELISM=false"
set "VNVOICE_ASR_DEVICE=auto"
set "VNVOICE_OCR_DEVICE=cpu"
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo Chua co moi truong .venv. Hay chay INSTALL.bat truoc.
  pause
  exit /b 1
)
set "PATH=%~dp0tools\ffmpeg\bin;%PATH%"
.venv\Scripts\python.exe run_vnvoice.py %*
set "RC=%errorlevel%"
if not "%RC%"=="0" (
  echo VNVoice exited with code %RC%. Check startup.log and native-PID.log.
  pause
)
exit /b %RC%
