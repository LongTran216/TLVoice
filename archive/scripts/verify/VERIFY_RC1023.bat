@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHONPATH=%CD%\src"
set "PATH=%CD%\tools\ffmpeg\bin;%CD%\tools\ffmpeg;%PATH%"
set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" (echo Run INSTALL.bat first & exit /b 1)
"%PY%" -m pytest -q tests/test_rc1010_recovery_director.py tests/test_rc1011_acoustic_workspace.py tests/test_rc1012_precision_acceptance.py tests/test_rc1013_identity_guard.py tests/test_rc1022_release_candidate.py tests/test_rc1023_shared_speech_pcm.py tests/test_rc115_shared_pcm.py tests/test_rc185_speaker_completion.py tests/test_rc260_acoustic_runtime.py tests/test_rc317_workflow_cache.py tests/test_rc332_evidence_integrity.py tests/test_rc336_pcm_publication.py tests/test_rc380_speech_map_cache.py tests/test_rc391_shared_hybrid_pcm.py tests/test_rc476_shared_pcm_evidence.py tests/test_rc496_shared_vad.py tests/test_rc506_owned_pcm.py tests/test_rc511_plan_pcm.py tests/test_rc566_pcm_validation.py tests/test_rc737_pcm_reuse.py tests/test_rc762_adaptive_speaker_evidence.py tests/test_rc810_shared_acoustic.py tests/test_rc81_scheduler.py tests/test_rc850_pcm_work_budget.py tests/test_rc970_compact_pcm.py tests/test_rc973_speaker_evidence_integrity.py tests/test_rc978_casting_pcm_identity.py tests/test_rc985_direct_wav_pcm.py tests/test_rc987_recovery_pcm_reuse.py tests/test_rc995_pcm_evidence_index.py tests/test_rc998_speaker_handoff.py
exit /b %errorlevel%
