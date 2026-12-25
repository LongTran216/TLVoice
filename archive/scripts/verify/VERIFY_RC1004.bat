@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHONPATH=%CD%\src"
set "PATH=%CD%\tools\ffmpeg\bin;%CD%\tools\ffmpeg;%PATH%"
set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" (echo Run INSTALL.bat first & exit /b 1)
where ffmpeg >nul 2>&1 || (echo Missing FFmpeg & exit /b 1)
where ffprobe >nul 2>&1 || (echo Missing FFprobe & exit /b 1)
"%PY%" tests\test_rc1003_review.py || exit /b 1
"%PY%" tests\test_rc1004_session.py || exit /b 1
"%PY%" scripts\benchmark_rc1004.py || exit /b 1
"%PY%" -m pytest -q tests/test_rc1002_linear_wav_integrity.py tests/test_rc650_deep_review.py tests/test_rc74_character_memory.py tests/test_rc455_continuity.py tests/test_video_mixer.py
exit /b %errorlevel%
