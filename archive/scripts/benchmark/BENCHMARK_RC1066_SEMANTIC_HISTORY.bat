@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHONPATH=%CD%\src"
set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" (echo Run INSTALL.bat first & exit /b 1)
if "%~1"=="" (echo Usage: %~nx0 source.txt [revision_j.zip] & exit /b 1)
if "%~2"=="" (
  "%PY%" scripts\benchmark_rc1066_semantic_history.py "%~1" --output reports\rc1066_k_semantic_history.json
) else (
  "%PY%" scripts\benchmark_rc1066_semantic_history.py "%~1" --baseline "%~2" --output reports\rc1066_k_semantic_history.json
)
exit /b %errorlevel%
