@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHONPATH=%CD%\src"
set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" (echo Run INSTALL.bat first & exit /b 1)
if "%~1"=="" (echo Usage: BENCHMARK_RC1066_PROVISIONAL.bat source.txt & exit /b 2)
"%PY%" scripts\benchmark_rc1066_provisional_overflow.py "%~1" --output reports\rc1066_j_provisional_overflow.json
exit /b %errorlevel%
