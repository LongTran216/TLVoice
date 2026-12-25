@echo off
set "PYTHONUTF8=1"
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\scan_environment.ps1"
exit /b %errorlevel%
