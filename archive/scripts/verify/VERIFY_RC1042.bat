@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHONPATH=%CD%\src"
set "PATH=%CD%\tools\ffmpeg\bin;%CD%\tools\ffmpeg;%PATH%"
set "HF_HUB_OFFLINE=1"
set "TRANSFORMERS_OFFLINE=1"
set "VNVOICE_INSTALL_OFFLINE=1"
set "PYTEST_DISABLE_PLUGIN_AUTOLOAD=1"
set "PYTEST_ADDOPTS="
set "PYTEST_PLUGINS="
set "VNVOICE_DATA_DIR="
set "QT_QPA_PLATFORM=offscreen"
set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" (echo Run INSTALL.bat first & exit /b 1)
if not exist reports mkdir reports
"%PY%" -m pytest -q tests/test_rc1042_adaptive_multi_engine.py tests/test_rc477_selective_consensus.py tests/test_rc71_consensus.py tests/test_rc80_cache.py tests/test_rc312_recognition.py tests/test_rc63_emotional_dubbing.py tests/test_rc1031_recognition_orchestrator.py --junitxml=reports/rc1042_local_focus.xml
if errorlevel 1 exit /b %errorlevel%
"%PY%" -m pytest -q tests/test_rc1041_autonomous_recognition.py tests/test_rc149_pipeline_recovery.py tests/test_rc150_inference_director.py tests/test_rc151_smart_hybrid.py tests/test_rc227_precision_intelligence.py tests/test_rc240_dialogue_recovery.py tests/test_rc291_exact_evidence.py tests/test_rc356_deep_recall.py tests/test_rc357_internal_omissions.py tests/test_rc553_adaptive_main_recovery.py tests/test_rc554_acoustic_recovery.py tests/test_rc555_recognition_evidence.py tests/test_rc556_partial_coverage.py tests/test_rc557_partial_agreement.py tests/test_rc558_recovery_cost.py tests/test_rc559_weak_confirmation.py tests/test_rc579_recovery_handoff.py tests/test_rc585_recovery_evidence.py tests/test_rc586_internal_gap.py tests/test_rc587_recovery_priority.py tests/test_rc864_shared_timing.py tests/test_rc873_pair_budget.py tests/test_rc874_recovery_decision.py --junitxml=reports/rc1042_local_recovery.xml
if errorlevel 1 exit /b %errorlevel%
"%PY%" -m pytest -q tests/test_rc1020_workflow_commit.py tests/test_rc1021_atomic_storage.py tests/test_rc1022_release_candidate.py tests/test_rc1023_shared_speech_pcm.py tests/test_rc1024_adaptive_padding_salvage.py tests/test_rc1025_persistent_character.py tests/test_rc1026_contextual_language.py tests/test_rc1027_semantic_dubbing.py tests/test_rc1028_visual_processing.py tests/test_rc1029_unified_storage.py tests/test_rc102_compact_navigation.py tests/test_rc1030_quality_gate.py tests/test_rc1032_acoustic_reasoning.py tests/test_rc1033_precision_speaker.py tests/test_rc1034_long_story.py tests/test_rc1035_offline_language.py tests/test_rc1036_natural_speech_clock.py tests/test_rc1037_temporal_visual.py tests/test_rc1038_professional_workspace.py tests/test_rc1039_shared_checkpoint_fingerprints.py tests/test_rc1040_production_evidence.py --junitxml=reports/rc1042_local_recent.xml
if errorlevel 1 exit /b %errorlevel%
"%PY%" -m pytest -q tests/test_asr_gap_recovery.py tests/test_rc1008_gap.py tests/test_rc1010_recovery_director.py tests/test_rc121_coverage.py tests/test_rc123_recall_verifier.py tests/test_rc125_recall_alignment.py tests/test_rc133_omission_recovery.py tests/test_rc141_recognition_director.py tests/test_rc325_recognition_report.py tests/test_rc339_gap_packing.py tests/test_rc340_gap_reuse.py tests/test_rc341_gap_retry.py tests/test_rc343_gap_evidence.py tests/test_rc344_aligned_gap.py tests/test_rc345_adaptive_gap.py tests/test_rc359_independent_gap.py tests/test_rc360_persistent_gap.py tests/test_rc362_short_gap.py tests/test_rc441_shared_recovery_budget.py tests/test_rc552_bulk_gap_efficiency.py tests/test_rc700_recovery_stop.py tests/test_rc702_auto_recovery_ledger.py tests/test_rc703_adaptive_recovery_plan.py tests/test_rc860_gap_residual.py tests/test_rc872_shared_gap_budget.py --junitxml=reports/rc1042_local_extra.xml
if errorlevel 1 exit /b %errorlevel%
"%PY%" -m pytest -q tests/test_rc64_emotion_features.py tests/test_rc65_emotion_review.py tests/test_rc110_production_emotion.py tests/test_rc254_independent_voice.py tests/test_rc938_hypothesis_consensus.py tests/test_rc977_independent_merge_evidence.py tests/test_rc332_evidence_integrity.py tests/test_rc397_evidence_budget.py tests/test_rc843_adaptive_local_evidence.py tests/test_sherpa_models_rc3.py --junitxml=reports/rc1042_local_more.xml
if errorlevel 1 exit /b %errorlevel%
exit /b 0
