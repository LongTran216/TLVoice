@echo off
setlocal
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (echo Run INSTALL.bat first & exit /b 1)
.venv\Scripts\python.exe scripts\verify_rc1086.py --output "%CD%\acceptance_rc1086_%RANDOM%_%RANDOM%" %*
exit /b %errorlevel%
