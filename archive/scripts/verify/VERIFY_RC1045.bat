@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTEST_DISABLE_PLUGIN_AUTOLOAD=1"
set "HF_HUB_OFFLINE=1"
set "TRANSFORMERS_OFFLINE=1"
set "QT_QPA_PLATFORM=offscreen"
set "PYTHONPATH=%CD%\src"
set "PATH=%CD%\tools\ffmpeg\bin;%CD%\tools\ffmpeg;%PATH%"
set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" (echo Run INSTALL.bat first & exit /b 1)
if not exist reports mkdir reports
"%PY%" -m pytest -q tests/test_gemini53.py tests/test_rc1015_local_translation.py tests/test_rc1026_contextual_language.py tests/test_rc1035_offline_language.py tests/test_rc1045_semantic_translation.py tests/test_rc106_batch_translation.py tests/test_rc160_contextual_translation.py tests/test_rc491_shared_qwen_resources.py tests/test_rc503_translation_voice.py tests/test_rc6_quota.py tests/test_rc713_contextual_intelligence.py tests/test_rc716_context_performance.py tests/test_rc722_semantic_intelligence.py tests/test_rc741_contextual_engine.py tests/test_rc752_semantic_translation.py tests/test_rc93_smart_translation.py tests/test_translation52.py tests/test_v62_export_translation.py --junitxml=reports/rc1045_local_group0.xml
if errorlevel 1 exit /b %errorlevel%
"%PY%" -m pytest -q tests/test_rc1020_workflow_commit.py tests/test_rc1021_atomic_storage.py tests/test_rc1022_release_candidate.py tests/test_rc1023_shared_speech_pcm.py tests/test_rc1024_adaptive_padding_salvage.py tests/test_rc1025_persistent_character.py tests/test_rc1027_semantic_dubbing.py tests/test_rc1028_visual_processing.py tests/test_rc1029_unified_storage.py tests/test_rc1030_quality_gate.py tests/test_rc1031_recognition_orchestrator.py tests/test_rc1032_acoustic_reasoning.py tests/test_rc1033_precision_speaker.py tests/test_rc1034_long_story.py tests/test_rc1036_natural_speech_clock.py tests/test_rc1037_temporal_visual.py tests/test_rc1038_professional_workspace.py tests/test_rc1039_shared_checkpoint_fingerprints.py tests/test_rc1040_production_evidence.py tests/test_rc1041_autonomous_recognition.py tests/test_rc1042_adaptive_multi_engine.py tests/test_rc1043_contextual_speaker.py tests/test_rc1044_narrative_reasoning.py --junitxml=reports/rc1045_local_group1.xml
if errorlevel 1 exit /b %errorlevel%
"%PY%" -m pytest -q tests/test_autonomous_150.py tests/test_production_151.py tests/test_rc704_autonomous_director.py tests/test_rc725_production_quality.py tests/test_rc755_production_validation.py tests/test_rc834_production_timing.py --junitxml=reports/rc1045_local_group2.xml
if errorlevel 1 exit /b %errorlevel%
exit /b 0
