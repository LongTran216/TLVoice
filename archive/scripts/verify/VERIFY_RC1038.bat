@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHONPATH=%CD%\src"
set "PATH=%CD%\tools\ffmpeg\bin;%CD%\tools\ffmpeg;%PATH%"
set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" (echo Run INSTALL.bat first & exit /b 1)
if not exist reports mkdir reports
"%PY%" -m pytest -q tests/test_rc1018_media_workspace.py tests/test_rc1038_professional_workspace.py tests/test_rc132_group_preview.py tests/test_rc287_geometry_cache.py tests/test_rc390_preview_lifecycle.py tests/test_rc583_preview_interaction.py tests/test_rc698_preview_singleflight.py tests/test_rc773_portrait.py tests/test_rc776_portrait_caption.py tests/test_rc777_frame_preview.py tests/test_rc779_preview_position.py tests/test_rc780_caption_scope.py tests/test_rc781_live_frame.py tests/test_rc782_portrait_precision.py tests/test_rc783_caption_fit.py tests/test_rc786_composition_control.py tests/test_rc888_preview_modernization.py tests/test_rc889_transport.py tests/test_rc891_workflow_studio.py tests/test_rc903_compact_preview.py tests/test_rc905_source_timeline.py tests/test_rc907_workspace_design.py tests/test_rc908_timeline_viewport.py tests/test_rc912_simple_workspace.py tests/test_rc913_sample_integrity.py tests/test_rc955_preview_request_identity.py --junitxml=reports/rc1038_local_workspace.xml
if errorlevel 1 exit /b %errorlevel%
"%PY%" -m pytest -q tests/test_rc1020_workflow_commit.py tests/test_rc1021_atomic_storage.py tests/test_rc1022_release_candidate.py tests/test_rc1023_shared_speech_pcm.py tests/test_rc1024_adaptive_padding_salvage.py tests/test_rc1025_persistent_character.py tests/test_rc1026_contextual_language.py tests/test_rc1027_semantic_dubbing.py tests/test_rc1028_visual_processing.py tests/test_rc1029_unified_storage.py tests/test_rc1030_quality_gate.py tests/test_rc1031_recognition_orchestrator.py tests/test_rc1032_acoustic_reasoning.py tests/test_rc1033_precision_speaker.py tests/test_rc1034_long_story.py tests/test_rc1035_offline_language.py tests/test_rc1036_natural_speech_clock.py tests/test_rc1037_temporal_visual.py --junitxml=reports/rc1038_local_recent.xml
if errorlevel 1 exit /b %errorlevel%
exit /b 0
