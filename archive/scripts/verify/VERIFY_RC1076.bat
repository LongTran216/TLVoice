@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHONDONTWRITEBYTECODE=1"
if not exist .venv\Scripts\python.exe (echo Run INSTALL.bat first & exit /b 1)
set "REPORT=%CD%\acceptance_rc1076_%RANDOM%_%RANDOM%"
.venv\Scripts\python.exe scripts\verify_rc1076.py --output "%REPORT%" %*
exit /b %errorlevel%
