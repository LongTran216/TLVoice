@echo off
setlocal
cd /d "%~dp0"
set "UV_LINK_MODE=copy"
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"
uv run vnvoice-runtime-diagnostics --json --save "reports\runtime_diagnostics.json"
if errorlevel 1 (
  echo.
  echo Runtime diagnostics failed. Check the Python environment and reports.
  exit /b 1
)
echo.
echo Diagnostic report saved to reports\runtime_diagnostics.json
endlocal
