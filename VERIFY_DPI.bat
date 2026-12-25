@echo off
cd /d "%~dp0"
.venv\Scripts\python.exe scripts\verify_dpi_matrix.py
exit /b %errorlevel%
