@echo off
setlocal
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (echo Run INSTALL_13_1.bat first & exit /b 1)
.venv\Scripts\python.exe scripts\download_models_13_1.py %*
exit /b %errorlevel%
