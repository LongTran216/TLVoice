@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHONPATH=%CD%\src"
set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" (echo Run INSTALL.bat first & exit /b 1)
if "%~1"=="" (echo Usage: BENCHMARK_RC1066_MEMORY.bat source.txt [8192 or 4096] [f16 or q8_0] [budget] & exit /b 2)
set "CTX=%~2"
if "%CTX%"=="" set "CTX=8192"
set "KV=%~3"
if "%KV%"=="" set "KV=f16"
set "BUDGET=%~4"
if "%BUDGET%"=="" set "BUDGET=100"
if not "%CTX%"=="8192" if not "%CTX%"=="4096" (echo Invalid context & exit /b 2)
if not "%KV%"=="f16" if not "%KV%"=="q8_0" (echo Invalid KV & exit /b 2)
"%PY%" scripts\benchmark_scene_ai.py "%~1" --managed --memory-mode low --context "%CTX%" --kv "%KV%" --chronological --budget "%BUDGET%" --evidence-db "reports\rc1066_i_memory_evidence.sqlite3" --output "reports\rc1066_i_%CTX%_%KV%_result.json"
exit /b %errorlevel%
