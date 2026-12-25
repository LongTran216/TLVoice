@echo off
setlocal
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (echo Run INSTALL.bat first & exit /b 1)
.venv\Scripts\python.exe scripts\benchmark_rc1076_architecture.py --output "%CD%\benchmark_rc1076_%RANDOM%_%RANDOM%.json" %*
exit /b %errorlevel%
