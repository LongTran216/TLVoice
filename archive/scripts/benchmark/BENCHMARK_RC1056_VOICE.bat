@echo off
setlocal
cd /d "%~dp0"
set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" (echo Run INSTALL.bat first & exit /b 1)
"%PY%" scripts\benchmark_rc1056_voice.py %*
exit /b %errorlevel%
