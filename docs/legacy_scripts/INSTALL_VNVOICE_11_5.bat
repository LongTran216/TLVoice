@echo off
cd /d "%~dp0"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0INSTALL_VNVOICE_11_5.ps1" %*
if errorlevel 1 (
  echo.
  echo Installation failed. See error above.
)
pause
