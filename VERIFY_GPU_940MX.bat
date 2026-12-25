@echo off
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" -m pytest -q tests\test_gpu_runtime.py
) else (
  python -m pytest -q tests\test_gpu_runtime.py
)
if errorlevel 1 exit /b 1
python -m compileall -q src\vnvoice\gpu_runtime.py src\vnvoice\video_ocr.py scripts\diagnose_gpu.py
