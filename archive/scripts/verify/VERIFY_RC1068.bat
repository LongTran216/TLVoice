@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHONPATH=%CD%\src"
set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" (echo Run INSTALL.bat first & exit /b 1)
"%PY%" tests\test_rc1068_dual_evidence.py -v
if errorlevel 1 exit /b 1
"%PY%" tests\test_rc1067_dual_upgrade.py -v
if errorlevel 1 exit /b 1
if /i not "%~1"=="--full" exit /b 0
call VERIFY_RC1067.bat --full
exit /b %errorlevel%
