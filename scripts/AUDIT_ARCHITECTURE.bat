@echo off
setlocal
cd /d "%~dp0.."
uv run python scripts\audit_architecture.py --source src\vnvoice --out reports\architecture
if errorlevel 1 exit /b 1
pause
