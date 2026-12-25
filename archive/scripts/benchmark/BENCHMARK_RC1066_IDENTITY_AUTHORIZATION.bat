@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHONPATH=%CD%\src"
set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" (echo Run INSTALL.bat first & exit /b 1)
if "%~2"=="" (echo Usage: %~nx0 source.txt baseline_O.zip [reference.json] & exit /b 1)
set "REF=%~3"
if not defined REF set "REF=reports\rc1066_h_assistant_reference.json"
"%PY%" scripts\benchmark_rc1066_identity_authorization.py "%~1" "%~2" "%REF%" --output reports\rc1066_revision_p.json
exit /b %errorlevel%
