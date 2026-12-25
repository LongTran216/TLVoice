@echo off
cd /d "%~dp0"
uv run --no-sync vnvoice
if errorlevel 1 pause
