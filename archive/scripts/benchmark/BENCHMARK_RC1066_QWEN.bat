@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHONPATH=%CD%\src"
set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" (echo Run INSTALL.bat first & exit /b 1)
if "%~1"=="" (echo Usage: BENCHMARK_RC1066_QWEN.bat source.txt [budget] [gold.json] & exit /b 2)
set "BUDGET=%~2"
if "%BUDGET%"=="" set "BUDGET=100"
if "%~3"=="" (
  "%PY%" scripts\benchmark_scene_ai.py "%~1" --managed --budget "%BUDGET%" --checkpoint reports\rc1066_h_qwen.sqlite3 --output reports\rc1066_h_qwen_result.json
) else (
  "%PY%" scripts\benchmark_scene_ai.py "%~1" --managed --budget "%BUDGET%" --gold "%~3" --checkpoint reports\rc1066_h_qwen.sqlite3 --output reports\rc1066_h_qwen_result.json
)
exit /b %errorlevel%
