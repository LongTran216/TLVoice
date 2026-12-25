@echo off
setlocal
if "%~2"=="" (
 echo Usage: BENCHMARK_ACESTEP_CPU.bat "ACE-Step root" "ACE-Step python.exe" [--duration 15 or 30] [--song]
 exit /b 2
)
set "ACE_ROOT=%~1"
set "ACE_PY=%~2"
shift
shift
set "DURATION=15"
set "SONG="
:args
if "%~1"=="" goto run
if "%~1"=="--duration" (
 set "DURATION=%~2"
 shift
 shift
 goto args
)
if "%~1"=="--song" (
 set "SONG=--song"
 shift
 goto args
)
exit /b 2
:run
if not exist "%ACE_ROOT%\acestep" (echo ACE-Step source folder missing. Run INSTALL_MUSIC.bat or select the correct folder. & exit /b 2)
if not exist "%ACE_PY%" (echo Python executable missing. For shared runtime use BENCHMARK_MUSIC_SHARED.bat. & exit /b 2)
"%ACE_PY%" "%~dp0scripts\benchmark_acestep_cpu.py" --ace-root "%ACE_ROOT%" --output "%~dp0reports\acestep_%DURATION%_%SONG%" --duration %DURATION% %SONG%
exit /b %errorlevel%
