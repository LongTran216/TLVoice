@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHONPATH=%CD%\src"
set "PATH=%CD%\tools\ffmpeg\bin;%CD%\tools\ffmpeg;%PATH%"
set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" (echo Run INSTALL.bat first & exit /b 1)
if not exist reports mkdir reports
"%PY%" -m pytest -q tests/test_rc1019_resource_director.py tests/test_rc1039_shared_checkpoint_fingerprints.py tests/test_rc115_shared_pcm.py tests/test_rc137_resource_director.py tests/test_rc150_inference_director.py tests/test_rc154_resource_director.py tests/test_rc176_unified_runtime.py tests/test_rc178_evidence_process.py tests/test_rc191_fingerprints.py tests/test_rc216_cache_eviction.py tests/test_rc231_resource_intelligence.py tests/test_rc261_resource_orchestration.py tests/test_rc312_recognition.py tests/test_rc316_resource_stability.py tests/test_rc317_workflow_cache.py tests/test_rc354_viewport_resources.py tests/test_rc369_checkpoint_epoch.py tests/test_rc379_runtime_handoff.py tests/test_rc394_relationship_resources.py tests/test_rc430_resource_inventory.py tests/test_rc466_checkpoint.py tests/test_rc472_subtitle_checkpoint.py tests/test_rc476_shared_pcm_evidence.py tests/test_rc480_speaker_checkpoint.py tests/test_rc491_shared_qwen_resources.py tests/test_rc571_resource_boundaries.py tests/test_rc572_region_checkpoint.py tests/test_rc600_cache_lifecycle.py tests/test_rc61_resources_appearance.py tests/test_rc639_review_model_lease.py tests/test_rc645_checkpoint_copy.py tests/test_rc654_completion_checkpoint.py tests/test_rc706_intelligent_resources.py tests/test_rc805_resources.py tests/test_rc807_foreground_resources.py tests/test_rc80_cache.py tests/test_rc825_inference_director.py tests/test_rc886_recovery_checkpoint_integrity.py tests/test_rc957_frame_cache_resource.py tests/test_rc962_reference_fingerprint.py tests/test_rc964_checkpoint_alias.py tests/test_rc966_checkpoint_fit_reuse.py tests/test_rc996_model_idle_activity.py tests/test_rc997_failure_isolation.py tests/test_rc998_speaker_handoff.py tests/test_rc999_composite_lease.py --junitxml=reports/rc1039_local_resource.xml
if errorlevel 1 exit /b %errorlevel%
"%PY%" -m pytest -q tests/test_rc1020_workflow_commit.py tests/test_rc1021_atomic_storage.py tests/test_rc1022_release_candidate.py tests/test_rc1023_shared_speech_pcm.py tests/test_rc1024_adaptive_padding_salvage.py tests/test_rc1025_persistent_character.py tests/test_rc1026_contextual_language.py tests/test_rc1027_semantic_dubbing.py tests/test_rc1028_visual_processing.py tests/test_rc1029_unified_storage.py tests/test_rc1030_quality_gate.py tests/test_rc1031_recognition_orchestrator.py tests/test_rc1032_acoustic_reasoning.py tests/test_rc1033_precision_speaker.py tests/test_rc1034_long_story.py tests/test_rc1035_offline_language.py tests/test_rc1036_natural_speech_clock.py tests/test_rc1037_temporal_visual.py tests/test_rc1038_professional_workspace.py --junitxml=reports/rc1039_local_recent.xml
if errorlevel 1 exit /b %errorlevel%
"%PY%" -m pytest -q tests/test_rc293_workspace_integrity.py --junitxml=reports/rc1039_local_rc293.xml
"%PY%" scripts/benchmark_rc1039_fingerprints.py --output reports/rc1039_local_benchmark.json
exit /b %errorlevel%
