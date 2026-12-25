@echo off
setlocal
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (echo Run INSTALL.bat first & exit /b 1)
set "PYTHONUTF8=1"
.venv\Scripts\python.exe scripts\verify_portable_runtime.py %*
exit /b %errorlevel%
