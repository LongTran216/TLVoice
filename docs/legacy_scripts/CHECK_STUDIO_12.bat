@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (echo Missing environment. & exit /b 1)
".venv\Scripts\python.exe" -m vnvoice.health_cli --save "%~dp0runtime_report.json"
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -m pytest -q tests
if errorlevel 1 exit /b 1
echo CHECK COMPLETED
