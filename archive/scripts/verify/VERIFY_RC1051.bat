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
"%PY%" -m pytest -q tests/test_asr_gap_recovery.py tests/test_rc1008_gap.py tests/test_rc1011_acoustic_workspace.py tests/test_rc1032_acoustic_reasoning.py tests/test_rc1041_autonomous_recognition.py tests/test_rc1051_recognition_geometry.py tests/test_rc149_pipeline_recovery.py tests/test_rc240_dialogue_recovery.py tests/test_rc244_speech_evidence.py tests/test_rc859_recovery_overlap.py tests/test_rc860_gap_residual.py tests/test_rc874_recovery_decision.py tests/test_rc918_coverage_index.py tests/test_rc960_coverage_snapshot.py --junitxml=reports/rc1051_local_core.xml
if errorlevel 1 exit /b %errorlevel%
"%PY%" -m pytest -q tests/test_rc1010_recovery_director.py tests/test_rc120_audio_enhancement.py tests/test_rc121_coverage.py tests/test_rc123_recall_verifier.py tests/test_rc124_deep_recall.py tests/test_rc125_recall_alignment.py tests/test_rc126_stereo_recall.py tests/test_rc128_acoustic_director.py tests/test_rc133_omission_recovery.py tests/test_rc142_acoustic_intelligence.py tests/test_rc246_acoustic_recovery.py tests/test_rc551_point_asr.py tests/test_rc552_bulk_gap_efficiency.py tests/test_rc553_adaptive_main_recovery.py tests/test_rc586_internal_gap.py tests/test_rc619_speech_recovery.py tests/test_rc657_context_recovery.py tests/test_rc857_speech_first_word_integrity.py tests/test_rc858_recovery_integrity.py tests/test_rc872_shared_gap_budget.py tests/test_rc94_speech_first.py tests/test_rc98_redesign.py --junitxml=reports/rc1051_local_asr.xml
if errorlevel 1 exit /b %errorlevel%
"%PY%" -m pytest -q tests/test_rc339_gap_packing.py tests/test_rc340_gap_reuse.py tests/test_rc341_gap_retry.py tests/test_rc343_gap_evidence.py tests/test_rc344_aligned_gap.py tests/test_rc345_adaptive_gap.py tests/test_rc359_independent_gap.py tests/test_rc360_persistent_gap.py tests/test_rc362_short_gap.py tests/test_rc894_recovery_director.py tests/test_rc897_recovery_stage_outcome.py tests/test_rc898_review_aware_recovery.py tests/test_rc899_short_cached_recovery.py tests/test_rc924_unified_evidence.py tests/test_rc925_partial_evidence.py tests/test_rc926_partial_trimmed.py tests/test_rc927_singleton_partial.py tests/test_rc928_raw_padding.py tests/test_rc929_raw_replay.py tests/test_rc932_region_state.py tests/test_rc934_residual_execution.py tests/test_rc935_grouped_raw_trimmed.py tests/test_rc936_content_overlap.py tests/test_rc987_recovery_pcm_reuse.py tests/test_rc989_trimmed_raw_read.py --junitxml=reports/rc1051_local_deep.xml
if errorlevel 1 exit /b %errorlevel%
"%PY%" -m pytest -q tests/test_rc1020_workflow_commit.py tests/test_rc1021_atomic_storage.py tests/test_rc1022_release_candidate.py tests/test_rc1023_shared_speech_pcm.py tests/test_rc1024_adaptive_padding_salvage.py tests/test_rc1025_persistent_character.py tests/test_rc1026_contextual_language.py tests/test_rc1027_semantic_dubbing.py tests/test_rc1028_visual_processing.py tests/test_rc1029_unified_storage.py tests/test_rc1030_quality_gate.py tests/test_rc1031_recognition_orchestrator.py tests/test_rc1033_precision_speaker.py tests/test_rc1034_long_story.py tests/test_rc1035_offline_language.py tests/test_rc1036_natural_speech_clock.py tests/test_rc1037_temporal_visual.py tests/test_rc1038_professional_workspace.py tests/test_rc1039_shared_checkpoint_fingerprints.py tests/test_rc1040_production_evidence.py tests/test_rc1042_adaptive_multi_engine.py tests/test_rc1043_contextual_speaker.py tests/test_rc1044_narrative_reasoning.py tests/test_rc1045_semantic_translation.py tests/test_rc1046_intelligent_voice.py tests/test_rc1047_motion_background.py tests/test_rc1048_workspace_redesign.py tests/test_rc1049_runtime_optimization.py tests/test_rc1050_integrated_acceptance.py --junitxml=reports/rc1051_local_recent.xml
if errorlevel 1 exit /b %errorlevel%
exit /b 0
