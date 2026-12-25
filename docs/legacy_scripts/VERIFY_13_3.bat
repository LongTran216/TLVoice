@echo off
setlocal EnableExtensions
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (echo [ERROR] Missing .venv. Run INSTALL.bat & exit /b 1)
set "PYTHONPATH=%CD%\src;%PYTHONPATH%"
".venv\Scripts\python.exe" scripts\model_manager_13_3.py --json || exit /b 1
".venv\Scripts\python.exe" -m vnvoice.engine_preflight_130 --json || exit /b 1
echo [OK] Dependency diagnostics finished. Model inference is NOT tested.
exit /b 0
