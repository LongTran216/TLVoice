@echo off
set "PYTHONUTF8=1"
cd /d "%~dp0"
set "PATH=%USERPROFILE%\.local\bin;%PATH%"
set UV_NATIVE_TLS=true
uv sync --python 3.11 --extra tts_vieneu --extra subtitle_offline --extra speaker_diarization --extra ocr --extra test
if errorlevel 1 goto fail
.venv\Scripts\python.exe scripts\install_voice_classifier.py
if errorlevel 1 goto fail
echo OK
pause
exit /b 0
:fail
echo Installation failed. See error above.
pause
exit /b 1
