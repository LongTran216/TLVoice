@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
if not exist ".venv\Scripts\python.exe" (echo Run INSTALL.bat first & exit /b 1)
".venv\Scripts\python.exe" scripts\benchmark_rc1066_engine24.py %*
exit /b %errorlevel%
