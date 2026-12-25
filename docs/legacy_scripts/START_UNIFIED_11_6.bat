@echo off
setlocal
cd /d "%~dp0"
set "VNVOICE_PORTABLE_ROOT=%CD%"
if exist "%CD%\..\tools\ffmpeg\bin\ffmpeg.exe" set "VNVOICE_FFMPEG_BIN=%CD%\..\tools\ffmpeg\bin"
if not exist ".venv\Scripts\python.exe" (
 echo Missing Python environment. Run INSTALL_UNIFIED_11_6.ps1 first.
 pause
 exit /b 1
)
".venv\Scripts\python.exe" -m vnvoice
if errorlevel 1 pause
