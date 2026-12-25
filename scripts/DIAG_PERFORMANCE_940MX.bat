@echo off
setlocal
cd /d "%~dp0\.."
echo ================================================
echo VNVoice - Performance diagnostics (RAM / VRAM / GPU / ASR / OCR)
echo ================================================
uv run python -c "import json; from vnvoice.gpu_runtime import runtime_profile; from vnvoice.resource_runtime import memory_snapshot,resource_plan; print(json.dumps({'runtime':runtime_profile(),'memory':memory_snapshot(),'resource_plan':resource_plan()},ensure_ascii=False,indent=2,default=str))"
if errorlevel 1 (
  echo.
  echo Diagnostic failed. Check uv environment and optional runtime dependencies.
  exit /b 1
)
echo.
echo Diagnostics complete. No model inference was started.
pause
endlocal
