@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHONPATH=%CD%\src"
set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" (echo Run INSTALL.bat first & exit /b 1)
if "%~2"=="" (echo Usage: %~nx0 source.txt revision_L.zip & exit /b 1)
"%PY%" scripts\benchmark_rc1066_focal_identity.py "%~1" "%~2" --reference reports\rc1066_h_assistant_reference.json --output reports\rc1066_m_focal_identity.json
exit /b %errorlevel%
