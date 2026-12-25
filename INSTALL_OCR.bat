@echo off
set "PYTHONUTF8=1"
cd /d "%~dp0"
set "PYTHONPATH=%~dp0src"
if not exist .venv\Scripts\python.exe (echo Run INSTALL.bat first & exit /b 1)
.venv\Scripts\python.exe -m vnvoice.ocr_setup %*
exit /b %errorlevel%
