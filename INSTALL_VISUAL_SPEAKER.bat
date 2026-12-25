@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHONPATH=%~dp0src"
if not exist ".venv\Scripts\python.exe" (
    echo Run INSTALL.bat first
    exit /b 1
)
.venv\Scripts\python.exe -m vnvoice.visual_model_setup install %*
exit /b %errorlevel%
