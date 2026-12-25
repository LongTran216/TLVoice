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
"%PY%" -m pytest -q tests/test_rc1040_production_evidence.py tests/test_rc199_release_hardening.py tests/test_rc177_production_acceptance.py tests/test_rc235_acceptance.py tests/test_rc236_portable_runtime.py tests/test_rc219_production_stability.py tests/test_rc1022_release_candidate.py --junitxml=reports/rc1040_local_focus.xml
if errorlevel 1 exit /b %errorlevel%
"%PY%" -m pytest -q tests/test_rc1020_workflow_commit.py tests/test_rc1021_atomic_storage.py tests/test_rc1023_shared_speech_pcm.py tests/test_rc1024_adaptive_padding_salvage.py tests/test_rc1025_persistent_character.py tests/test_rc1026_contextual_language.py tests/test_rc1027_semantic_dubbing.py tests/test_rc1028_visual_processing.py tests/test_rc1029_unified_storage.py tests/test_rc1030_quality_gate.py tests/test_rc1031_recognition_orchestrator.py tests/test_rc1032_acoustic_reasoning.py tests/test_rc1033_precision_speaker.py tests/test_rc1034_long_story.py tests/test_rc1035_offline_language.py tests/test_rc1036_natural_speech_clock.py tests/test_rc1037_temporal_visual.py tests/test_rc1038_professional_workspace.py tests/test_rc1039_shared_checkpoint_fingerprints.py --junitxml=reports/rc1040_local_recent.xml
if errorlevel 1 exit /b %errorlevel%
"%PY%" -m pytest -q tests/test_acceptance_metrics.py tests/test_rc1012_precision_acceptance.py tests/test_rc145_recognition_acceptance.py tests/test_rc153_acceptance_suite.py tests/test_rc170_recognition_acceptance.py tests/test_rc236_verification_evidence.py tests/test_rc439_acceptance_evidence.py tests/test_rc490_identity_acceptance.py tests/test_rc570_integrated_evidence.py tests/test_rc642_acceptance.py tests/test_rc651_acceptance.py tests/test_rc653_acoustic_acceptance.py tests/test_rc669_acceptance_and_lifecycle.py tests/test_rc717_acceptance_integrity.py tests/test_rc736_system_deep_audit.py tests/test_rc745_release_evidence.py tests/test_rc755_production_validation.py tests/test_rc7_integrated_acceptance.py tests/test_rc7_next_acceptance.py --junitxml=reports/rc1040_local_acceptance.xml
if errorlevel 1 exit /b %errorlevel%
exit /b 0
