@echo off
setlocal
cd /d "%~dp0"
call INSTALL.bat -AllModels %*
exit /b %errorlevel%
