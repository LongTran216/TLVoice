@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
 echo [ERROR] Python environment not installed. Run INSTALL_STUDIO_12.bat first.
 exit /b 2
)
".venv\Scripts\python.exe" -m vnvoice.release_gate --root "%CD%" --output "%CD%\release_audit.json" --strict
if errorlevel 1 (
 echo [WARNING] Release prerequisites incomplete. See release_audit.json
 exit /b 2
)
echo Preflight passed. This does not certify inference or Windows clean installation.
