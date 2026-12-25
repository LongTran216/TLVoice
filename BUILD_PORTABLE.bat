@echo off
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File portable_build\build_portable.ps1 -SkipModelDownload %*
exit /b %errorlevel%
