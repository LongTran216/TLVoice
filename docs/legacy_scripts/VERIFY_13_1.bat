@echo off
setlocal
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (echo Missing .venv & exit /b 1)
.venv\Scripts\python.exe scripts\verify_13_1.py %*
exit /b %errorlevel%
