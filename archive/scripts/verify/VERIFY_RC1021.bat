@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHONPATH=%CD%\src"
set "PATH=%CD%\tools\ffmpeg\bin;%CD%\tools\ffmpeg;%PATH%"
set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" (echo Run INSTALL.bat first & exit /b 1)
"%PY%" -m pytest -q tests/test_rc1021_atomic_storage.py tests/test_rc21_windows_install.py tests/test_rc23_fusion_review.py tests/test_rc378_vtt_integrity.py tests/test_rc386_video_recovery.py tests/test_rc652_evidence_store.py tests/test_rc654_completion_checkpoint.py tests/test_rc668_mixed_store.py tests/test_rc63_emotional_dubbing.py tests/test_music_rc48.py tests/test_music_rc49.py tests/test_video_tools45.py tests/test_rc1020_workflow_commit.py tests/test_rc704_autonomous_director.py tests/test_rc705_self_verification.py tests/test_rc708_integrity.py tests/test_rc709_stabilization.py tests/test_rc710_task_plan.py tests/test_rc732_self_healing.py tests/test_rc744_reliability.py tests/test_rc197_batch_resume.py tests/test_rc734_workspace.py tests/test_rc725_production_quality.py tests/test_rc130_production_director.py tests/test_rc707_workflow.py tests/test_rc726_decision_core.py tests/test_autonomous_150.py tests/test_batch_158.py tests/test_production_151.py tests/test_rc230_production_optimization.py tests/test_rc294_production_hardening.py tests/test_rc500_production_hardening.py tests/test_rc755_production_validation.py tests/test_rc757_autonomous_recognition.py tests/test_rc820_autonomous_recognition.py tests/test_rc834_production_timing.py tests/test_rc1015_local_translation.py tests/test_rc1016_natural_tail.py tests/test_rc1017_subtitle_tracker.py tests/test_rc1018_media_workspace.py tests/test_rc1019_resource_director.py
exit /b %errorlevel%
