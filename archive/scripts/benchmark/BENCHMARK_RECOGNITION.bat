@echo off
setlocal
set "PYTHONUTF8=1"
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (echo Run INSTALL.bat first & exit /b 1)
.venv\Scripts\python.exe scripts\benchmark_recognition.py %*
exit /b %errorlevel%
