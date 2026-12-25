@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHONPATH=%CD%\src"
set "PATH=%CD%\tools\ffmpeg\bin;%CD%\tools\ffmpeg;%PATH%"
set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" (echo Run INSTALL.bat first & exit /b 1)
"%PY%" -m pytest -q tests/test_dub_prosody.py tests/test_dubbing54.py tests/test_dubbing_126.py tests/test_dubbing_refit_next.py tests/test_rc1002_linear_wav_integrity.py tests/test_rc1016_natural_tail.py tests/test_rc116_dubbing_safety.py tests/test_rc155_foreground_dubbing.py tests/test_rc161_tts_memory.py tests/test_rc186_tts_completion.py tests/test_rc188_dubbing_worker.py tests/test_rc193_dubbing_sync.py tests/test_rc238_voice_dubbing.py tests/test_rc288_dubbing_rollback.py tests/test_rc373_tts_performance.py tests/test_rc382_tts_signal_guard.py tests/test_rc437_natural_dubbing.py tests/test_rc509_tts_cpu_budget.py tests/test_rc598_tts_reference_reuse.py tests/test_rc599_shared_audio.py tests/test_rc603_tts_calibration.py tests/test_rc604_tts_calibration_persistence.py tests/test_rc605_tts_reload_admission.py tests/test_rc60_adaptive_tts.py tests/test_rc613_incremental_tts.py tests/test_rc615_dubbing_speed_reuse.py tests/test_rc634_tts_audit.py tests/test_rc636_dubbing_transform_reuse.py tests/test_rc63_emotional_dubbing.py tests/test_rc66_dubbing_quality.py tests/test_rc674_tts_empty_recovery.py tests/test_rc6_dubbing.py tests/test_rc714_render_integrity.py tests/test_rc723_cue_recovery.py tests/test_rc742_natural_voice.py tests/test_rc7_dub_reliability.py tests/test_rc833_pre_dub_timing.py tests/test_rc913_sample_integrity.py tests/test_rc961_tts_idle_handoff.py tests/test_subtitle_dubbing61.py tests/test_subtitle_dubbing_duration83.py tests/test_tts_voice_1251.py
if errorlevel 1 exit /b 1
"%PY%" scripts\benchmark_rc1016_natural_dubbing.py
exit /b %errorlevel%
