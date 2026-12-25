@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHONPATH=%CD%\src"
set "PATH=%CD%\tools\ffmpeg\bin;%CD%\tools\ffmpeg;%PATH%"
set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" (echo Run INSTALL.bat first & exit /b 1)
"%PY%" -m pytest -q tests/test_rc1019_resource_director.py tests/test_rc809_media_execution.py tests/test_rc316_resource_stability.py tests/test_rc807_foreground_resources.py tests/test_rc997_failure_isolation.py tests/test_rc998_speaker_handoff.py tests/test_rc999_composite_lease.py tests/test_rc1000_nested_failure.py tests/test_rc1001_failed_model_reacquire.py
if errorlevel 1 exit /b 1
"%PY%" -m pytest -q tests/test_rc137_resource_director.py tests/test_rc154_resource_director.py tests/test_rc261_resource_orchestration.py tests/test_rc264_runtime_director.py tests/test_rc289_idle_lease.py tests/test_rc290_adaptive_lease.py tests/test_rc379_runtime_handoff.py tests/test_rc438_runtime_guards.py tests/test_rc509_tts_cpu_budget.py tests/test_rc571_resource_boundaries.py tests/test_rc706_intelligent_resources.py tests/test_rc733_performance_director.py tests/test_rc57_performance.py tests/test_rc605_tts_reload_admission.py tests/test_job_manager.py tests/test_rc1007_runtime.py
if errorlevel 1 exit /b 1
call VERIFY_RC1018.bat
exit /b %errorlevel%
