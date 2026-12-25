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
"%PY%" -m pytest -q tests/test_balanced_removal_12331.py tests/test_ocr_autodiscovery_12310.py tests/test_ocr_batch_rc7.py tests/test_ocr_quality_guard_rc7.py tests/test_ocr_setup.py tests/test_ocr_temporal_consensus_rc7.py tests/test_ocr_timing_refinement.py tests/test_rc1028_visual_processing.py tests/test_rc1037_temporal_visual.py tests/test_rc1047_motion_background.py tests/test_rc148_dynamic_visual.py tests/test_rc175_visual_restoration.py tests/test_rc190_restoration.py tests/test_rc315_media_processing.py tests/test_rc351_ocr_consensus.py tests/test_rc376_lazy_ocr_refinement.py tests/test_rc565_ocr_exact_optimization.py tests/test_rc670_media_diagnostics.py tests/test_rc7_ocr_preview_parity.py tests/test_rc7_ocr_throughput.py tests/test_rc7_removal_geometry.py tests/test_rc7_removal_workspace.py tests/test_rc956_media_cache_budget.py tests/test_rc959_stale_media_abort.py tests/test_removal_layout_12317.py tests/test_removal_preview_layout_12315.py tests/test_removal_pro_152.py tests/test_removal_pro_1571.py tests/test_subtitle_removal_1232.py tests/test_subtitle_removal_1233.py tests/test_subtitle_removal_1234.py tests/test_subtitle_removal_1235.py tests/test_video_ocr_extraction.py --junitxml=reports/rc1047_local_visual.xml
if errorlevel 1 exit /b %errorlevel%
"%PY%" -m pytest -q tests/test_rc1020_workflow_commit.py tests/test_rc1021_atomic_storage.py tests/test_rc1022_release_candidate.py tests/test_rc1023_shared_speech_pcm.py tests/test_rc1024_adaptive_padding_salvage.py tests/test_rc1025_persistent_character.py tests/test_rc1026_contextual_language.py tests/test_rc1027_semantic_dubbing.py tests/test_rc1029_unified_storage.py tests/test_rc1030_quality_gate.py tests/test_rc1031_recognition_orchestrator.py tests/test_rc1032_acoustic_reasoning.py tests/test_rc1033_precision_speaker.py tests/test_rc1034_long_story.py tests/test_rc1035_offline_language.py tests/test_rc1036_natural_speech_clock.py tests/test_rc1038_professional_workspace.py tests/test_rc1039_shared_checkpoint_fingerprints.py tests/test_rc1040_production_evidence.py tests/test_rc1041_autonomous_recognition.py tests/test_rc1042_adaptive_multi_engine.py tests/test_rc1043_contextual_speaker.py tests/test_rc1044_narrative_reasoning.py tests/test_rc1045_semantic_translation.py tests/test_rc1046_intelligent_voice.py --junitxml=reports/rc1047_local_recent.xml
if errorlevel 1 exit /b %errorlevel%
exit /b 0
