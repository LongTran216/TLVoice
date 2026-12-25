@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHONPATH=%CD%\src"
set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" (echo Run INSTALL.bat first & exit /b 1)
"%PY%" tests\test_rc1071_postposed_boundary.py -v
if errorlevel 1 exit /b 1
if /i "%~1"=="--full" (
  call VERIFY_RC1070.bat --full
) else (
  call VERIFY_RC1070.bat
)
exit /b %errorlevel%
