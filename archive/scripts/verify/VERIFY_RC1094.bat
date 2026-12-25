@echo off
setlocal
cd /d "%~dp0"
set UV_LINK_MODE=copy
where uv >nul 2>nul
if errorlevel 1 (
  echo [ERROR] uv is required. Install uv and retry.
  exit /b 2
)
uv run --no-sync python -m compileall -q src\vnvoice
if errorlevel 1 exit /b 3
uv run --no-sync python -m pytest -q tests\test_rc1093_slideshow_manifest_integrity.py tests\test_rc765_long_video_composer.py
if errorlevel 1 exit /b 4
echo [PASS] RC1094 targeted verification completed.
exit /b 0
