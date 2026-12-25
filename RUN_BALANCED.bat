@echo off
setlocal
cd /d "%~dp0"
rem Avoid Windows hardlink fallback noise on cross-volume uv caches.
set "UV_LINK_MODE=copy"
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"
set "TOKENIZERS_PARALLELISM=false"
uv run vnvoice
endlocal
