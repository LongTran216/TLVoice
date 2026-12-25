@echo off
setlocal
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (echo Run INSTALL.bat first & exit /b 1)
.venv\Scripts\python.exe scripts\benchmark_rc1077_recovery.py --output "%CD%\benchmark_rc1077_%RANDOM%_%RANDOM%.json" %*
exit /b %errorlevel%
