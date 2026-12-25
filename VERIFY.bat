@echo off
set "PYTHONUTF8=1"
cd /d "%~dp0"
set "PYTHONPATH=%~dp0src"
if not exist .venv\Scripts\python.exe (echo Run INSTALL.bat first & exit /b 1)
set "PATH=%~dp0tools\ffmpeg\bin;%PATH%"
.venv\Scripts\python.exe scripts\verify_install.py || exit /b 1
.venv\Scripts\python.exe -m pytest -q
exit /b %errorlevel%
