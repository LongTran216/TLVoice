@echo off
setlocal EnableExtensions
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (echo [ERROR] Missing .venv. Run INSTALL.bat & exit /b 1)
set "PYTHONPATH=%CD%\src;%PYTHONPATH%"
call VERIFY_13_3.bat || exit /b 1
".venv\Scripts\python.exe" -m pytest -q tests\test_speaker_134.py tests\test_speaker_supervisor.py tests\test_speaker_progress_130.py || exit /b 1
exit /b 0
