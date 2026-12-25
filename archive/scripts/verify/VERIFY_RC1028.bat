@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHONPATH=%CD%\src"
set "PATH=%CD%\tools\ffmpeg\bin;%CD%\tools\ffmpeg;%PATH%"
set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" (echo Run INSTALL.bat first & exit /b 1)
"%PY%" -m pytest -q tests/test_balanced_removal_12331.py tests/test_ocr_autodiscovery_12310.py tests/test_ocr_batch_rc7.py tests/test_ocr_quality_guard_rc7.py tests/test_ocr_setup.py tests/test_ocr_temporal_consensus_rc7.py tests/test_ocr_timing_refinement.py tests/test_rc1017_subtitle_tracker.py tests/test_rc1028_visual_processing.py tests/test_rc144_hybrid_intelligence.py tests/test_rc148_dynamic_visual.py tests/test_rc151_smart_hybrid.py tests/test_rc157_adaptive_hybrid.py tests/test_rc175_visual_restoration.py tests/test_rc190_restoration.py tests/test_rc315_media_processing.py tests/test_rc351_ocr_consensus.py tests/test_rc376_lazy_ocr_refinement.py tests/test_rc391_shared_hybrid_pcm.py tests/test_rc419_hybrid.py tests/test_rc565_ocr_exact_optimization.py tests/test_rc7_ocr_preview_parity.py tests/test_rc7_ocr_throughput.py tests/test_rc7_removal_geometry.py tests/test_rc7_removal_workspace.py tests/test_removal_layout_12317.py tests/test_removal_preview_layout_12315.py tests/test_removal_pro_152.py tests/test_removal_pro_1571.py tests/test_subtitle_removal_1232.py tests/test_subtitle_removal_1233.py tests/test_subtitle_removal_1234.py tests/test_subtitle_removal_1235.py tests/test_video_ocr_extraction.py tests/test_rc1020_workflow_commit.py tests/test_rc1021_atomic_storage.py tests/test_rc1022_release_candidate.py tests/test_rc1023_shared_speech_pcm.py tests/test_rc1024_adaptive_padding_salvage.py tests/test_rc1025_persistent_character.py tests/test_rc1026_contextual_language.py tests/test_rc1027_semantic_dubbing.py --junitxml=reports/rc1028_local_regression.xml
exit /b %errorlevel%
