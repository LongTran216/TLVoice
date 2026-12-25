@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHONPATH=%CD%\src"
set "PATH=%CD%\tools\ffmpeg\bin;%CD%\tools\ffmpeg;%PATH%"
set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" (echo Run INSTALL.bat first & exit /b 1)
"%PY%" -m pytest -q tests/test_gemini53.py tests/test_quality_center_next.py tests/test_rc1003_review.py tests/test_rc1005_context.py tests/test_rc1015_local_translation.py tests/test_rc1020_workflow_commit.py tests/test_rc1026_contextual_language.py tests/test_rc106_batch_translation.py tests/test_rc160_contextual_translation.py tests/test_rc238_voice_dubbing.py tests/test_rc25_quality.py tests/test_rc502_media_workflow.py tests/test_rc503_translation_voice.py tests/test_rc657_context_recovery.py tests/test_rc67_cleanup.py tests/test_rc713_contextual_intelligence.py tests/test_rc716_context_performance.py tests/test_rc722_semantic_intelligence.py tests/test_rc741_contextual_engine.py tests/test_rc752_semantic_translation.py tests/test_rc93_smart_translation.py tests/test_translation52.py tests/test_v62_export_translation.py --junitxml=reports/rc1026_local_regression.xml
if errorlevel 1 exit /b %errorlevel%
"%PY%" -m pytest -q tests/test_rc1003_review.py tests/test_rc1013_identity_guard.py tests/test_rc1014_narrative_continuity.py tests/test_rc1021_atomic_storage.py tests/test_rc1023_shared_speech_pcm.py tests/test_rc1025_persistent_character.py tests/test_rc306_memory.py tests/test_rc457_shared_memory.py tests/test_rc478_rival_identity.py tests/test_rc479_speaker_context.py tests/test_rc485_speaker_correction.py tests/test_rc537_character_audit.py tests/test_rc540_unified_review.py tests/test_rc544_compact_speaker_workspace.py tests/test_rc547_av_resolution.py tests/test_rc597_locked_speaker_binding.py tests/test_rc721_character_intelligence.py tests/test_rc74_character_memory.py tests/test_rc750_character_director.py tests/test_rc75_profile_cache.py tests/test_rc762_adaptive_speaker_evidence.py tests/test_rc763_intelligent_speaker_profile.py tests/test_rc764_adaptive_speaker_recovery.py tests/test_rc977_independent_merge_evidence.py tests/test_rc980_identity_review_integrity.py tests/test_rc983_review_queue.py tests/test_rc984_resolution_integrity.py --junitxml=reports/rc1026_local_previous_focus.xml
if errorlevel 1 exit /b %errorlevel%
exit /b 0
