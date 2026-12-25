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
"%PY%" -m pytest -q tests/test_rc1043_contextual_speaker.py tests/test_rc248_contextual_speaker.py tests/test_rc250_identity_verification.py tests/test_rc251_turn_context.py tests/test_rc978_casting_pcm_identity.py tests/test_rc72_identity.py tests/test_rc381_speaker_overlap.py tests/test_rc254_independent_voice.py --junitxml=reports/rc1043_local_focus.xml
if errorlevel 1 exit /b %errorlevel%
"%PY%" -m pytest -q tests/test_122_speaker_progress.py tests/test_rc134_casting_consensus.py tests/test_rc203_speaker_regions.py tests/test_rc243_speaker_accuracy.py tests/test_rc253_unified_speaker.py tests/test_rc372_speaker_identity.py tests/test_rc445_pronoun_identity.py tests/test_rc480_speaker_checkpoint.py tests/test_rc490_identity_acceptance.py tests/test_rc501_speaker_coordination.py tests/test_rc523_speaker_navigation.py tests/test_rc544_compact_speaker_workspace.py tests/test_rc59_speaker.py tests/test_rc73_speaker_alignment.py tests/test_rc762_adaptive_speaker_evidence.py tests/test_rc772_live_speaker_review.py tests/test_rc955_preview_request_identity.py tests/test_rc974_casting_profile_gate.py tests/test_rc981_speaker_correction.py tests/test_speaker59.py tests/test_speaker_1411.py tests/test_speaker_engines_106.py tests/test_speaker_refinement.py tests/test_voice_classifier.py --junitxml=reports/rc1043_local_group0.xml
if errorlevel 1 exit /b %errorlevel%
"%PY%" -m pytest -q tests/test_rc1013_identity_guard.py tests/test_rc171_speaker_intelligence.py tests/test_rc223_contextual_speaker.py tests/test_rc247_binary_evidence.py tests/test_rc258_speaker_report.py tests/test_rc393_identity_recovery.py tests/test_rc478_rival_identity.py tests/test_rc485_speaker_correction.py tests/test_rc492_model_identity.py tests/test_rc521_speaker_workspace.py tests/test_rc527_active_speaker.py tests/test_rc596_shared_speaker_words.py tests/test_rc712_speaker_priority.py tests/test_rc758_speaker_review.py tests/test_rc763_intelligent_speaker_profile.py tests/test_rc87_speaker_guard.py tests/test_rc972_speaker_inference_pruning.py tests/test_rc975_mixed_speaker_preflight.py tests/test_rc982_speaker_audition.py tests/test_speaker_132.py tests/test_speaker_casting.py tests/test_speaker_modes1084.py tests/test_speaker_review_rc54.py --junitxml=reports/rc1043_local_group1.xml
if errorlevel 1 exit /b %errorlevel%
"%PY%" -m pytest -q tests/test_rc1033_precision_speaker.py tests/test_rc185_speaker_completion.py tests/test_rc241_voice_evidence.py tests/test_rc249_speaker_boundary.py tests/test_rc349_voice_evidence.py tests/test_rc410_dynamic_identity.py tests/test_rc479_speaker_context.py tests/test_rc486_auto_speaker.py tests/test_rc498_actual_identity.py tests/test_rc522_speaker_progress.py tests/test_rc529_visual_identity.py tests/test_rc597_locked_speaker_binding.py tests/test_rc729_deep_speaker.py tests/test_rc759_turn_priority.py tests/test_rc764_adaptive_speaker_recovery.py tests/test_rc939_evidence_identity.py tests/test_rc973_speaker_evidence_integrity.py tests/test_rc980_identity_review_integrity.py tests/test_rc998_speaker_handoff.py tests/test_speaker_134.py tests/test_speaker_director_rc18.py tests/test_speaker_progress_130.py tests/test_speaker_supervisor.py --junitxml=reports/rc1043_local_group2.xml
if errorlevel 1 exit /b %errorlevel%
"%PY%" -m pytest -q tests/test_rc1020_workflow_commit.py tests/test_rc1021_atomic_storage.py tests/test_rc1022_release_candidate.py tests/test_rc1023_shared_speech_pcm.py tests/test_rc1024_adaptive_padding_salvage.py tests/test_rc1025_persistent_character.py tests/test_rc1026_contextual_language.py tests/test_rc1027_semantic_dubbing.py tests/test_rc1028_visual_processing.py tests/test_rc1029_unified_storage.py tests/test_rc102_compact_navigation.py tests/test_rc1030_quality_gate.py tests/test_rc1031_recognition_orchestrator.py tests/test_rc1032_acoustic_reasoning.py tests/test_rc1034_long_story.py tests/test_rc1035_offline_language.py tests/test_rc1036_natural_speech_clock.py tests/test_rc1037_temporal_visual.py tests/test_rc1038_professional_workspace.py tests/test_rc1039_shared_checkpoint_fingerprints.py tests/test_rc1040_production_evidence.py tests/test_rc1041_autonomous_recognition.py tests/test_rc1042_adaptive_multi_engine.py --junitxml=reports/rc1043_local_recent.xml
if errorlevel 1 exit /b %errorlevel%
"%PY%" -m pytest -q tests/test_autonomous_150.py tests/test_production_151.py tests/test_rc704_autonomous_director.py tests/test_rc985_direct_wav_pcm.py tests/test_rc88_compact.py tests/test_speech_timing.py tests/test_rc265_stage_metrics.py --junitxml=reports/rc1043_local_production.xml
if errorlevel 1 exit /b %errorlevel%
exit /b 0
