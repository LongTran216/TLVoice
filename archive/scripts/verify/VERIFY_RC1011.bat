@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHONPATH=%CD%\src"
set "PATH=%CD%\tools\ffmpeg\bin;%CD%\tools\ffmpeg;%PATH%"
set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" (echo Run INSTALL.bat first & exit /b 1)
"%PY%" -m pytest -q tests/test_rc1010_recovery_director.py tests/test_asr_resume_next.py tests/test_rc1008_gap.py tests/test_rc872_shared_gap_budget.py tests/test_rc328_budget.py tests/test_asr_gap_recovery.py tests/test_rc859_recovery_overlap.py tests/test_rc325_recognition_report.py tests/test_rc327_recognition.py tests/test_rc727_adaptive_recognition.py tests/test_rc821_adaptive_recognition.py tests/test_rc822_recognition_orchestrator.py tests/test_rc551_point_asr.py tests/test_rc700_recovery_stop.py tests/test_rc663_completion_pipeline.py tests/test_rc654_completion_checkpoint.py tests/test_rc649_completion_run.py tests/test_rc1011_acoustic_workspace.py tests/test_rc555_recognition_evidence.py tests/test_rc240_dialogue_recovery.py tests/test_rc521_speaker_workspace.py tests/test_rc544_compact_speaker_workspace.py tests/test_asr_workspace_rc30.py tests/test_rc655_shared_region.py tests/test_rc987_recovery_pcm_reuse.py tests/test_rc564_shared_processing.py tests/test_rc94_speech_first.py tests/test_rc857_speech_first_word_integrity.py tests/test_rc244_speech_evidence.py tests/test_rc262_speech_evidence.py tests/test_rc681_word_acoustic.py tests/test_rc684_quality_gate.py tests/test_rc685_resolution.py tests/test_rc1003_review.py tests/test_rc1006_integrity.py tests/test_rc1007_runtime.py tests/test_rc682_persistent_words.py tests/test_rc682_completion.py tests/test_rc875_shared_alignment_hints.py tests/test_rc234_intelligent_workspace.py tests/test_rc242_quality_choices.py tests/test_rc552_bulk_gap_efficiency.py tests/test_rc356_deep_recall.py tests/test_rc359_independent_gap.py tests/test_rc339_gap_packing.py tests/test_rc441_shared_recovery_budget.py tests/test_rc366_recovery_performance.py tests/test_rc362_short_gap.py tests/test_rc653_acoustic_acceptance.py tests/test_rc1004_session.py tests/test_rc1005_context.py
if errorlevel 1 exit /b 1
"%PY%" scripts\benchmark_rc1011_regions.py
exit /b %errorlevel%
