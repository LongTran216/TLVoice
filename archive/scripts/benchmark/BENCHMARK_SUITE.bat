@echo off
setlocal
set "PYTHONUTF8=1"
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (echo Run INSTALL.bat first & exit /b 1)
set "PYTHONPATH=%~dp0src"
.venv\Scripts\python.exe -m vnvoice.acceptance_suite %*
exit /b %errorlevel%
