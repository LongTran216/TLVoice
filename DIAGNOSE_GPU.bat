@echo off
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" scripts\diagnose_gpu.py
) else (
  python scripts\diagnose_gpu.py
)
echo.
pause
