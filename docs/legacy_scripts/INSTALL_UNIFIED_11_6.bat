@echo off
cd /d "%~dp0"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0INSTALL_UNIFIED_11_6.ps1" %*
if errorlevel 1 pause
