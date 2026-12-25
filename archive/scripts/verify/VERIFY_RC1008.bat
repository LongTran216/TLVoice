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
"%PY%" tests\test_rc1005_context.py || exit /b 1
"%PY%" tests\test_rc1006_integrity.py || exit /b 1
"%PY%" tests\test_rc1007_runtime.py || exit /b 1
"%PY%" tests\test_rc1008_gap.py || exit /b 1
"%PY%" -m pytest -q tests/test_studio_sessions.py tests/test_rc437_natural_dubbing.py tests/test_rc6_dubbing.py tests/test_rc528_av_fusion.py tests/test_rc535_av_rebind.py tests/test_rc160_contextual_translation.py tests/test_rc1002_linear_wav_integrity.py tests/test_rc650_deep_review.py tests/test_rc74_character_memory.py tests/test_rc455_continuity.py tests/test_video_mixer.py
exit /b %errorlevel%
