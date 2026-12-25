@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Missing project environment. Run INSTALL.bat first.
    exit /b 1
)
set "PYTHONPATH=%CD%\src"
set "QT_QPA_PLATFORM=offscreen"
".venv\Scripts\python.exe" -m compileall -q src
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -m pytest -q tests\test_video_mixer.py tests\test_rc1090_adaptive_tts_8gb.py tests\test_rc161_tts_memory.py tests\test_rc605_tts_reload_admission.py tests\test_rc961_tts_idle_handoff.py tests\test_rc773_portrait.py tests\test_rc1003_review.py tests\test_rc51_workflow_regressions.py tests\test_finish_workspace.py tests\test_rc97_video_workspace.py
if errorlevel 1 exit /b 1
echo RC1091 targeted checks passed. This is not hardware or full-suite certification.
exit /b 0
