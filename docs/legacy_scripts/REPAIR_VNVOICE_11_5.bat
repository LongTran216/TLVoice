@echo off
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0REPAIR_VNVOICE_11_5.ps1" -WithSpeaker
pause
