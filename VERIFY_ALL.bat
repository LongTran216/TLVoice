@echo off
setlocal
cd /d "%~dp0"
call INSTALL.bat -VerifyOnly
exit /b %errorlevel%
