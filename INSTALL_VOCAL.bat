@echo off
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\install_vocal.ps1"
set "RESULT=%errorlevel%"
if not "%RESULT%"=="0" echo Vocal installation failed. See error above.
pause
exit /b %RESULT%
