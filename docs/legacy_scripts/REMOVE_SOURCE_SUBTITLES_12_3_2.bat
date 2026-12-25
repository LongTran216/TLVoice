@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
 echo [ERROR] Chua cai moi truong .venv. Chay INSTALL_STUDIO_12.bat truoc.
 exit /b 1
)
".venv\Scripts\python.exe" -m vnvoice.subtitle_removal %*
exit /b %ERRORLEVEL%
