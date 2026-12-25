@echo off
cd /d "%~dp0"
if "%~1"=="" (
 echo Usage: VERIFY_VOCAL.bat "short-song.wav"
 exit /b 2
)
"%~dp0.venv\Scripts\python.exe" "%~dp0VERIFY_VOCAL.py" "%~1"
exit /b %errorlevel%
