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
"%PY%" -m pytest -q tests/test_balanced_removal_12331.py tests/test_ocr_autodiscovery_12310.py tests/test_ocr_batch_rc7.py tests/test_ocr_quality_guard_rc7.py tests/test_ocr_setup.py tests/test_ocr_temporal_consensus_rc7.py tests/test_ocr_timing_refinement.py tests/test_rc1028_visual_processing.py tests/test_rc1037_temporal_visual.py tests/test_rc1047_motion_background.py tests/test_rc148_dynamic_visual.py tests/test_rc175_visual_restoration.py tests/test_rc190_restoration.py tests/test_rc315_media_processing.py tests/test_rc351_ocr_consensus.py tests/test_rc376_lazy_ocr_refinement.py tests/test_rc565_ocr_exact_optimization.py tests/test_rc670_media_diagnostics.py tests/test_rc7_ocr_preview_parity.py tests/test_rc7_ocr_throughput.py tests/test_rc7_removal_geometry.py tests/test_rc7_removal_workspace.py tests/test_rc956_media_cache_budget.py tests/test_rc959_stale_media_abort.py tests/test_removal_layout_12317.py tests/test_removal_preview_layout_12315.py tests/test_removal_pro_152.py tests/test_removal_pro_1571.py tests/test_subtitle_removal_1232.py tests/test_subtitle_removal_1233.py tests/test_subtitle_removal_1234.py tests/test_subtitle_removal_1235.py tests/test_video_ocr_extraction.py --junitxml=reports/rc1048_local_group1.xml
if errorlevel 1 exit /b %errorlevel%
"%PY%" -m pytest -q tests/test_rc1020_workflow_commit.py tests/test_rc1021_atomic_storage.py tests/test_rc1022_release_candidate.py tests/test_rc1023_shared_speech_pcm.py tests/test_rc1024_adaptive_padding_salvage.py tests/test_rc1025_persistent_character.py tests/test_rc1026_contextual_language.py tests/test_rc1027_semantic_dubbing.py tests/test_rc1029_unified_storage.py tests/test_rc1030_quality_gate.py tests/test_rc1031_recognition_orchestrator.py tests/test_rc1032_acoustic_reasoning.py tests/test_rc1033_precision_speaker.py tests/test_rc1034_long_story.py tests/test_rc1035_offline_language.py tests/test_rc1036_natural_speech_clock.py tests/test_rc1038_professional_workspace.py tests/test_rc1039_shared_checkpoint_fingerprints.py tests/test_rc1040_production_evidence.py tests/test_rc1041_autonomous_recognition.py tests/test_rc1042_adaptive_multi_engine.py tests/test_rc1043_contextual_speaker.py tests/test_rc1044_narrative_reasoning.py tests/test_rc1045_semantic_translation.py tests/test_rc1046_intelligent_voice.py --junitxml=reports/rc1048_local_group2.xml
if errorlevel 1 exit /b %errorlevel%
"%PY%" -m pytest -q tests/test_rc1048_workspace_redesign.py tests/test_unified_160.py tests/test_rc177_production_acceptance.py tests/test_rc197_batch_resume.py tests/test_release_170.py tests/test_rc7_dub_reliability.py tests/test_batch_158.py tests/test_media_batch_audit.py tests/test_production_151.py tests/test_rc106_batch_translation.py tests/test_rc108_speech_production.py tests/test_rc109_production_mix.py --junitxml=reports/rc1048_local_group3.xml
if errorlevel 1 exit /b %errorlevel%
"%PY%" -m pytest -q tests/test_rc110_production_emotion.py tests/test_rc111_caption_production.py tests/test_rc130_production_director.py tests/test_rc156_adaptive_batch.py tests/test_rc219_production_stability.py tests/test_rc230_production_optimization.py tests/test_rc257_workspace_production.py tests/test_rc294_production_hardening.py tests/test_rc301_batch.py tests/test_rc500_production_hardening.py tests/test_rc725_production_quality.py tests/test_rc755_production_validation.py --junitxml=reports/rc1048_local_group4.xml
if errorlevel 1 exit /b %errorlevel%
"%PY%" -m pytest -q tests/test_rc834_production_timing.py tests/test_rc98_production_audit.py tests/test_rc912_simple_workspace.py tests/test_rc907_workspace_design.py tests/test_rc903_compact_preview.py tests/test_rc888_preview_modernization.py tests/test_rc779_preview_position.py tests/test_rc777_frame_preview.py tests/test_rc767_composer_workspace.py tests/test_rc955_preview_request_identity.py tests/test_rc698_preview_singleflight.py tests/test_rc693_preview_status.py --junitxml=reports/rc1048_local_group5.xml
if errorlevel 1 exit /b %errorlevel%
"%PY%" -m pytest -q tests/test_rc7_preview_selection.py --junitxml=reports/rc1048_local_group6.xml
if errorlevel 1 exit /b %errorlevel%
exit /b 0
