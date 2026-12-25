@echo off
setlocal EnableExtensions
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (echo [ERROR] Run INSTALL_13_2.bat first & exit /b 1)
set "PYTHONPATH=%CD%\src;%PYTHONPATH%"
.venv\Scripts\python.exe -m vnvoice.engine_preflight_130 --json || exit /b 1
.venv\Scripts\python.exe -c "from vnvoice.speaker_diarization import verify_engine; verify_engine('speechbrain'); print('SpeechBrain import OK')" || exit /b 1
if exist ".venv-pyannote\Scripts\python.exe" (
 .venv\Scripts\python.exe -c "from vnvoice.speaker_diarization import verify_engine; verify_engine('pyannote'); print('pyannote import OK')" || exit /b 1
)
echo [OK] Imports passed. Model inference is not tested by this script.
exit /b 0
