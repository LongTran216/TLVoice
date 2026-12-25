@echo off
setlocal
cd /d "%~dp0"
rem Explicit offline trial. Environment is scoped to this process tree.
set "HF_HUB_OFFLINE=1"
set "VNVOICE_TTS_SHARED_AUDIO=1"
call RUN.bat %*
exit /b %errorlevel%
