@echo off
setlocal
cd /d "%~dp0"
set "PYTHONPATH=%~dp0src"
set "PYTHONUTF8=1"
if not exist ".venv\Scripts\python.exe" (echo Run INSTALL.bat first & exit /b 1)
.venv\Scripts\python.exe scripts\install_asr.py %*
exit /b %errorlevel%
