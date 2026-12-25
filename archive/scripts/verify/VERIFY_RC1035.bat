@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHONPATH=%CD%\src"
set "PATH=%CD%\tools\ffmpeg\bin;%CD%\tools\ffmpeg;%PATH%"
set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" (echo Run INSTALL.bat first & exit /b 1)
if not exist reports mkdir reports
"%PY%" -m pytest -q tests/test_gemini53.py tests/test_quality_center_next.py tests/test_rc1003_review.py tests/test_rc1005_context.py tests/test_rc1015_local_translation.py tests/test_rc1026_contextual_language.py tests/test_rc1029_unified_storage.py tests/test_rc1035_offline_language.py tests/test_rc106_batch_translation.py tests/test_rc160_contextual_translation.py tests/test_rc238_voice_dubbing.py tests/test_rc25_quality.py tests/test_rc466_managed_runtime.py tests/test_rc470_subtitle_context.py tests/test_rc472_subtitle_checkpoint.py tests/test_rc479_speaker_context.py tests/test_rc480_speaker_checkpoint.py tests/test_rc491_shared_qwen_resources.py tests/test_rc492_model_identity.py tests/test_rc493_adaptive_ai_performance.py tests/test_rc494_lazy_story_ai.py tests/test_rc502_media_workflow.py tests/test_rc503_translation_voice.py tests/test_rc67_cleanup.py tests/test_rc713_contextual_intelligence.py tests/test_rc716_context_performance.py tests/test_rc722_semantic_intelligence.py tests/test_rc725_production_quality.py tests/test_rc734_workspace.py tests/test_rc741_contextual_engine.py tests/test_rc752_semantic_translation.py tests/test_rc93_smart_translation.py tests/test_v62_export_translation.py tests/test_workflow_review.py tests/test_rc671_source_digest.py tests/test_rc492_quality_cache.py tests/test_rc6_quota.py tests/test_translation52.py --junitxml=reports/rc1035_local_translation.xml
if errorlevel 1 exit /b %errorlevel%
"%PY%" -m pytest -q tests/test_rc1020_workflow_commit.py tests/test_rc1021_atomic_storage.py tests/test_rc1022_release_candidate.py tests/test_rc1023_shared_speech_pcm.py tests/test_rc1024_adaptive_padding_salvage.py tests/test_rc1025_persistent_character.py tests/test_rc1027_semantic_dubbing.py tests/test_rc1028_visual_processing.py tests/test_rc102_compact_navigation.py tests/test_rc1030_quality_gate.py tests/test_rc1031_recognition_orchestrator.py tests/test_rc1032_acoustic_reasoning.py tests/test_rc1033_precision_speaker.py tests/test_rc1034_long_story.py --junitxml=reports/rc1035_local_recent.xml
if errorlevel 1 exit /b %errorlevel%
exit /b 0
