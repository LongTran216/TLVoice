@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHONPATH=%CD%\src"
set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" (echo Run INSTALL.bat first & exit /b 1)
if "%~1"=="" (echo Usage: BENCHMARK_RC1066_SEMANTIC_FRAMES.bat source.txt & exit /b 2)
"%PY%" scripts\benchmark_rc1066_semantic_frames.py "%~1" --output reports\rc1066_revision_f_local.json
exit /b %errorlevel%
