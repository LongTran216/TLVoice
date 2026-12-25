@echo off
setlocal
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (echo Run INSTALL.bat first & exit /b 1)
set "REPORT=%CD%\acceptance_rc1086_full_%RANDOM%_%RANDOM%"
.venv\Scripts\python.exe scripts\production_acceptance.py --output "%REPORT%" --require-lock --tests --test-shard-size 5 --timeout 180 %*
exit /b %errorlevel%
