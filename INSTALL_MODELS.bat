@echo off
set "PYTHONUTF8=1"
setlocal EnableExtensions
cd /d "%~dp0"
set "PYTHONPATH=%~dp0src"
if not exist ".venv\Scripts\python.exe" (echo [ERROR] Run INSTALL.bat first & exit /b 1)
.venv\Scripts\python.exe scripts\download_models_13_2.py %*
exit /b %errorlevel%
