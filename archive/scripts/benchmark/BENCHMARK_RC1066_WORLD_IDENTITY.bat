@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHONPATH=%CD%\src"
set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" (echo Run INSTALL.bat first & exit /b 1)
if "%~1"=="" (echo Usage: BENCHMARK_RC1066_WORLD_IDENTITY.bat source.txt & exit /b 2)
"%PY%" scripts\benchmark_rc1066_world_identity.py "%~1" --output reports\rc1066_revision_g_local.json
exit /b %errorlevel%
