@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHONPATH=%CD%\src"
if not exist ".venv\Scripts\python.exe" (echo Run INSTALL.bat first & exit /b 1)
".venv\Scripts\python.exe" scripts\benchmark_rc1071_context_regression.py %*
exit /b %errorlevel%
