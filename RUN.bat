@echo off
set "PYTHONUTF8=1"
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (echo Run INSTALL.bat first & exit /b 1)
set "PATH=%~dp0tools\ffmpeg\bin;%PATH%"
.venv\Scripts\python.exe run_vnvoice.py %*
set "RC=%errorlevel%"
if not "%RC%"=="0" (
 echo VNVoice exited with code %RC%. Check startup.log and native-PID.log.
 pause
)
exit /b %RC%
