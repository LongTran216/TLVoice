@echo off
setlocal
cd /d "%~dp0"
echo Remove the optional Piper runtime added by RC1088.
echo This keeps the original VieNeu TTS engine and all VNVoice data.
echo.
if exist ".venv\Scripts\python.exe" (
  uv pip uninstall --python ".venv\Scripts\python.exe" piper-tts
) else (
  echo Project .venv was not found. Run this script from the VNVoice project folder.
  pause
  exit /b 1
)
echo.
if exist "models\piper" (
  choice /m "Delete downloaded Piper model files in models\piper to reclaim disk space"
  if errorlevel 2 goto done
  if errorlevel 1 rmdir /s /q "models\piper"
)
:done
echo.
echo Piper optional runtime cleanup finished.
echo VieNeu, voice library records, WAV references and project audio were not touched.
pause
