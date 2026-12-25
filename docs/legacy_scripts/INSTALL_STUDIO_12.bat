@echo off
setlocal
cd /d "%~dp0"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0INSTALL_UNIFIED_11_6.ps1" %*
if errorlevel 1 (echo Setup failed. & pause & exit /b 1)
".venv\Scripts\python.exe" -m vnvoice.health_cli
pause
