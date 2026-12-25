@echo off
setlocal
cd /d "%~dp0"
python -m compileall -q src tests\test_rc1093_slideshow_manifest_integrity.py tests\test_video_mixer.py tests\test_rc1090_adaptive_tts_8gb.py
if errorlevel 1 exit /b 1
python -m pytest -q tests\test_rc1093_slideshow_manifest_integrity.py tests\test_video_mixer.py tests\test_rc1090_adaptive_tts_8gb.py tests\test_rc97_video_workspace.py tests\test_rc905_source_timeline.py tests\test_rc961_tts_idle_handoff.py
exit /b %errorlevel%
