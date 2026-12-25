@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHONPATH=%CD%\src"
set "PATH=%CD%\tools\ffmpeg\bin;%CD%\tools\ffmpeg;%PATH%"
set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" (echo Run INSTALL.bat first & exit /b 1)
"%PY%" -m pytest -q tests/test_rc1018_media_workspace.py tests/test_timeline_math.py tests/test_rc314_timeline_geometry.py tests/test_rc563_timeline_dirty.py tests/test_rc375_timeline_transaction.py tests/test_rc905_source_timeline.py tests/test_rc908_timeline_viewport.py tests/test_rc909_detail.py tests/test_rc910_detail_store.py tests/test_rc911_incremental_detail.py tests/test_rc955_preview_request_identity.py tests/test_rc583_preview_interaction.py tests/test_rc7_preview_selection.py tests/test_rc390_preview_lifecycle.py tests/test_rc903_compact_preview.py tests/test_rc907_workspace_design.py tests/test_rc912_simple_workspace.py
if errorlevel 1 exit /b 1
"%PY%" -m pytest -q tests/test_balanced_removal_12331.py tests/test_ocr_autodiscovery_12310.py tests/test_ocr_batch_rc7.py tests/test_ocr_quality_guard_rc7.py tests/test_ocr_setup.py tests/test_ocr_temporal_consensus_rc7.py tests/test_ocr_timing_refinement.py tests/test_rc144_hybrid_intelligence.py tests/test_rc148_dynamic_visual.py tests/test_rc151_smart_hybrid.py tests/test_rc157_adaptive_hybrid.py tests/test_rc175_visual_restoration.py tests/test_rc190_restoration.py tests/test_rc315_media_processing.py tests/test_rc334_balanced_repair.py tests/test_rc351_ocr_consensus.py tests/test_rc376_lazy_ocr_refinement.py tests/test_rc391_shared_hybrid_pcm.py tests/test_rc419_hybrid.py tests/test_rc565_ocr_exact_optimization.py tests/test_rc7_ocr_preview_parity.py tests/test_rc7_ocr_throughput.py tests/test_rc7_removal_geometry.py tests/test_rc7_removal_workspace.py tests/test_rc807_foreground_resources.py tests/test_removal_layout_12317.py tests/test_removal_preview_layout_12315.py tests/test_removal_pro_152.py tests/test_removal_pro_1571.py tests/test_subtitle_removal_1232.py tests/test_subtitle_removal_1233.py tests/test_subtitle_removal_1234.py tests/test_subtitle_removal_1235.py tests/test_video_ocr_extraction.py tests/test_rc1017_subtitle_tracker.py tests/test_rc1010_recovery_director.py tests/test_rc1011_acoustic_workspace.py tests/test_rc1012_precision_acceptance.py tests/test_rc1013_identity_guard.py tests/test_rc1014_narrative_continuity.py tests/test_rc1015_local_translation.py tests/test_rc1016_natural_tail.py
if errorlevel 1 exit /b 1
"%PY%" scripts\benchmark_rc1018_media_workspace.py
exit /b %errorlevel%
