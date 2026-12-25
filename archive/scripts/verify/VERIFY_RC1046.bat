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
"%PY%" -m pytest -q tests/test_completion_update.py tests/test_dub_prosody.py tests/test_dubbing54.py tests/test_dubbing_126.py tests/test_dubbing_refit_next.py tests/test_pipeline_integrity_rc21.py tests/test_rc116_dubbing_safety.py tests/test_rc139_verification_cache.py tests/test_rc155_foreground_dubbing.py tests/test_rc161_tts_memory.py tests/test_rc164_narration.py tests/test_rc166_narration_quality.py tests/test_rc168_narration_performance.py tests/test_rc186_tts_completion.py tests/test_rc188_dubbing_worker.py tests/test_rc193_dubbing_sync.py tests/test_rc238_voice_dubbing.py tests/test_rc288_dubbing_rollback.py --junitxml=reports/rc1046_local_group0.xml
if errorlevel 1 exit /b %errorlevel%
"%PY%" -m pytest -q tests/test_rc313_voice_performance.py tests/test_rc329_retry_integrity.py tests/test_rc373_tts_performance.py tests/test_rc382_tts_signal_guard.py tests/test_rc437_natural_dubbing.py tests/test_rc504_voice_integrity.py tests/test_rc509_tts_cpu_budget.py tests/test_rc587_recovery_priority.py tests/test_rc598_tts_reference_reuse.py tests/test_rc602_quality_budget.py tests/test_rc603_tts_calibration.py tests/test_rc604_tts_calibration_persistence.py tests/test_rc605_tts_reload_admission.py tests/test_rc606_review_session_reuse.py tests/test_rc608_precision_review.py tests/test_rc609_narration_quality.py tests/test_rc60_adaptive_tts.py tests/test_rc610_shared_quality.py --junitxml=reports/rc1046_local_group1.xml
if errorlevel 1 exit /b %errorlevel%
"%PY%" -m pytest -q tests/test_rc613_incremental_tts.py tests/test_rc615_dubbing_speed_reuse.py tests/test_rc619_speech_recovery.py tests/test_rc620_recovery_integrity.py tests/test_rc621_evidence_binding.py tests/test_rc627_recovery_balance.py tests/test_rc628_aligned_recovery.py tests/test_rc629_repeat_recovery.py tests/test_rc630_recovery_priority.py tests/test_rc631_adaptive_speech_repair.py tests/test_rc632_repair_join.py tests/test_rc633_repair_consolidation.py tests/test_rc634_tts_audit.py tests/test_rc636_dubbing_transform_reuse.py tests/test_rc638_review_digest_reuse.py tests/test_rc639_review_model_lease.py tests/test_rc63_emotional_dubbing.py tests/test_rc641_repair_batch_admission.py --junitxml=reports/rc1046_local_group2.xml
if errorlevel 1 exit /b %errorlevel%
"%PY%" -m pytest -q tests/test_rc66_dubbing_quality.py tests/test_rc674_tts_empty_recovery.py tests/test_rc6_dubbing.py tests/test_rc731_adaptive_voice.py tests/test_rc742_natural_voice.py tests/test_rc753_adaptive_voice.py tests/test_rc7_dub_reliability.py tests/test_rc833_pre_dub_timing.py tests/test_rc858_recovery_integrity.py tests/test_rc961_tts_idle_handoff.py tests/test_subtitle_dubbing61.py tests/test_subtitle_dubbing_duration83.py tests/test_tts_voice_1251.py --junitxml=reports/rc1046_local_group3.xml
if errorlevel 1 exit /b %errorlevel%
"%PY%" -m pytest -q tests/test_rc1020_workflow_commit.py tests/test_rc1021_atomic_storage.py tests/test_rc1022_release_candidate.py tests/test_rc1023_shared_speech_pcm.py tests/test_rc1024_adaptive_padding_salvage.py tests/test_rc1025_persistent_character.py tests/test_rc1026_contextual_language.py tests/test_rc1027_semantic_dubbing.py tests/test_rc1028_visual_processing.py tests/test_rc1029_unified_storage.py tests/test_rc1030_quality_gate.py tests/test_rc1031_recognition_orchestrator.py tests/test_rc1032_acoustic_reasoning.py tests/test_rc1033_precision_speaker.py tests/test_rc1034_long_story.py tests/test_rc1035_offline_language.py tests/test_rc1036_natural_speech_clock.py tests/test_rc1037_temporal_visual.py tests/test_rc1038_professional_workspace.py tests/test_rc1039_shared_checkpoint_fingerprints.py tests/test_rc1040_production_evidence.py tests/test_rc1041_autonomous_recognition.py tests/test_rc1042_adaptive_multi_engine.py tests/test_rc1043_contextual_speaker.py tests/test_rc1044_narrative_reasoning.py tests/test_rc1045_semantic_translation.py tests/test_rc1046_intelligent_voice.py --junitxml=reports/rc1046_local_group4.xml
if errorlevel 1 exit /b %errorlevel%
exit /b 0
