@echo off
setlocal
set "PYTHONUTF8=1"
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (echo Run INSTALL.bat first & exit /b 1)
if /i "%~1"=="--offline" goto verify
where uv >nul 2>nul || (echo uv missing & exit /b 1)
uv pip freeze --python .venv\Scripts\python.exe > "%TEMP%\vnvoice-rapid-freeze.txt"
if errorlevel 1 exit /b 1
powershell -NoProfile -Command "Get-Content (Join-Path $env:TEMP 'vnvoice-rapid-freeze.txt') | Where-Object { $_ -match '^[A-Za-z0-9_.-]+==' -and $_ -notmatch '^vnvoice==' } | Set-Content (Join-Path $env:TEMP 'vnvoice-rapid-constraints.txt') -Encoding ASCII"
if errorlevel 1 exit /b 1
uv pip install --python .venv\Scripts\python.exe --constraint "%TEMP%\vnvoice-rapid-constraints.txt" rapidocr==3.10.0
if errorlevel 1 exit /b 1
:verify
.venv\Scripts\python.exe -m vnvoice.rapid_setup %*
exit /b %errorlevel%
