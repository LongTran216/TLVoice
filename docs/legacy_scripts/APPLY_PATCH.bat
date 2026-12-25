@echo off
setlocal
cd /d "%~dp0"
if not exist "src\vnvoice\main.py" (echo ERROR: Patch files missing & pause & exit /b 1)
if not exist "..\VNVoice\src\vnvoice\main.py" (echo ERROR: Extract this ZIP beside the VNVoice folder, then run this BAT & pause & exit /b 1)
set "DEST=..\VNVoice\src\vnvoice"
copy /Y "src\vnvoice\main.py" "%DEST%\main.py" || exit /b 1
copy /Y "src\vnvoice\subtitle_ai.py" "%DEST%\subtitle_ai.py" || exit /b 1
echo PATCH APPLIED. Restart VNVoice.
pause
