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
"%PY%" -m pytest -q tests/test_rc1001_failed_model_reacquire.py tests/test_rc1047_motion_background.py tests/test_rc1049_runtime_optimization.py tests/test_rc290_adaptive_lease.py tests/test_rc505_loaded_inventory.py tests/test_rc605_tts_reload_admission.py tests/test_rc617_inventory_scan.py tests/test_rc996_model_idle_activity.py --junitxml=reports/rc1049_local_core.xml
if errorlevel 1 exit /b %errorlevel%
"%PY%" -m pytest -q tests/test_rc1019_resource_director.py tests/test_rc137_resource_director.py tests/test_rc154_resource_director.py tests/test_rc231_resource_intelligence.py tests/test_rc261_resource_orchestration.py tests/test_rc264_runtime_director.py tests/test_rc289_idle_lease.py tests/test_rc316_resource_stability.py tests/test_rc322_sequence_lease.py tests/test_rc379_runtime_handoff.py tests/test_rc430_resource_inventory.py tests/test_rc438_runtime_guards.py tests/test_rc571_resource_boundaries.py tests/test_rc639_review_model_lease.py tests/test_rc706_intelligent_resources.py tests/test_rc805_resources.py tests/test_rc807_foreground_resources.py tests/test_rc956_media_cache_budget.py tests/test_rc957_frame_cache_resource.py tests/test_rc961_tts_idle_handoff.py tests/test_rc999_composite_lease.py --junitxml=reports/rc1049_local_resources.xml
if errorlevel 1 exit /b %errorlevel%
"%PY%" -m pytest -q tests/test_rc1006_integrity.py tests/test_rc1039_shared_checkpoint_fingerprints.py tests/test_rc161_tts_memory.py tests/test_rc169_content_cache.py tests/test_rc293_workspace_integrity.py tests/test_rc492_model_identity.py tests/test_rc492_quality_cache.py tests/test_rc503_translation_voice.py tests/test_rc504_voice_integrity.py tests/test_rc506_owned_pcm.py tests/test_rc599_shared_audio.py tests/test_rc614_revision.py tests/test_rc615_dubbing_speed_reuse.py tests/test_rc753_adaptive_voice.py tests/test_rc964_checkpoint_alias.py --junitxml=reports/rc1049_local_tts.xml
if errorlevel 1 exit /b %errorlevel%
"%PY%" -m pytest -q tests/test_rc1020_workflow_commit.py tests/test_rc1021_atomic_storage.py tests/test_rc1022_release_candidate.py tests/test_rc1023_shared_speech_pcm.py tests/test_rc1024_adaptive_padding_salvage.py tests/test_rc1025_persistent_character.py tests/test_rc1026_contextual_language.py tests/test_rc1027_semantic_dubbing.py tests/test_rc1028_visual_processing.py tests/test_rc1029_unified_storage.py tests/test_rc1030_quality_gate.py tests/test_rc1031_recognition_orchestrator.py tests/test_rc1032_acoustic_reasoning.py tests/test_rc1033_precision_speaker.py tests/test_rc1034_long_story.py tests/test_rc1035_offline_language.py tests/test_rc1036_natural_speech_clock.py tests/test_rc1037_temporal_visual.py tests/test_rc1038_professional_workspace.py tests/test_rc1040_production_evidence.py tests/test_rc1041_autonomous_recognition.py tests/test_rc1042_adaptive_multi_engine.py tests/test_rc1043_contextual_speaker.py tests/test_rc1044_narrative_reasoning.py tests/test_rc1045_semantic_translation.py tests/test_rc1046_intelligent_voice.py tests/test_rc1048_workspace_redesign.py --junitxml=reports/rc1049_local_recent.xml
if errorlevel 1 exit /b %errorlevel%
exit /b 0
