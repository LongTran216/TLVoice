@echo off
setlocal
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (echo Run INSTALL.bat first & exit /b 1)
set "PYTHONUTF8=1"
set "PYTHONPATH=%~dp0src"
.venv\Scripts\python.exe -m vnvoice.library_recovery_cli %*
exit /b %errorlevel%
