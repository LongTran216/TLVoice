@echo off
setlocal
cd /d "%~dp0"
set "PYTHONPATH=%~dp0src"
set "PYTHONUTF8=1"
if not exist ".venv\Scripts\python.exe" (echo Run INSTALL.bat first & exit /b 1)
.venv\Scripts\python.exe -m vnvoice.subtitle_context_review %*
exit /b %errorlevel%
