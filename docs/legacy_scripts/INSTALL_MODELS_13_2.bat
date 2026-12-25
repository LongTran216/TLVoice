@echo off
setlocal EnableExtensions
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (echo [ERROR] Run INSTALL_13_2.bat first & exit /b 1)
.venv\Scripts\python.exe scripts\download_models_13_2.py %*
exit /b %errorlevel%
