@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTEST_DISABLE_PLUGIN_AUTOLOAD=1"
set "HF_HUB_OFFLINE=1"
set "TRANSFORMERS_OFFLINE=1"
set "QT_QPA_PLATFORM=offscreen"
set "PYTHONPATH=%CD%\src"
set "PATH=%CD%\tools\ffmpeg\bin;%CD%\tools\ffmpeg;%PATH%"
set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" (echo Run INSTALL.bat first & exit /b 1)
if not exist reports mkdir reports
"%PY%" scripts/benchmark_rc1048_workspace.py --output reports/rc1048_local_workspace.json
exit /b %errorlevel%
