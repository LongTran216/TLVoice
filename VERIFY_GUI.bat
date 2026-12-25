@echo off
setlocal
set "PYTHONUTF8=1"
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (echo Run INSTALL.bat first & exit /b 1)
set "PATH=%~dp0tools\ffmpeg\bin;%PATH%"
.venv\Scripts\python.exe scripts/verify_startup_scope.py
if errorlevel 1 exit /b 1
set "VNVOICE_SAFE_START=0"
.venv\Scripts\python.exe scripts\verify_gui_startup.py
if errorlevel 1 exit /b 1
set "VNVOICE_SAFE_START=1"
.venv\Scripts\python.exe scripts\verify_gui_startup.py
exit /b %errorlevel%
