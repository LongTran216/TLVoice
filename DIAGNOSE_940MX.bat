@echo off
setlocal
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
 echo Chua co moi truong .venv. Hay chay INSTALL.bat truoc.
 pause
 exit /b 1
)
set "PATH=%~dp0tools\ffmpeg\bin;%PATH%"
.venv\Scripts\python.exe scripts\diagnose_gpu.py
.venv\Scripts\python.exe -c "import sys; print('Python:',sys.version)"
echo.
echo Kiem tra Windows: mo Task Manager ^> Performance de xem GPU 0/1, Dedicated GPU memory.
echo Bao cao tren la kha nang thu vien; chua phai benchmark toc do.
pause
