@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHONPATH=%CD%\src"
set "PATH=%CD%\tools\ffmpeg\bin;%CD%\tools\ffmpeg;%PATH%"
set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" (echo Run INSTALL.bat first & exit /b 1)
"%PY%" -m pytest -q tests/test_rc1010_recovery_director.py tests/test_asr_resume_next.py tests/test_rc1008_gap.py tests/test_rc872_shared_gap_budget.py tests/test_rc328_budget.py tests/test_asr_gap_recovery.py tests/test_rc859_recovery_overlap.py tests/test_rc325_recognition_report.py tests/test_rc327_recognition.py tests/test_rc727_adaptive_recognition.py tests/test_rc821_adaptive_recognition.py tests/test_rc822_recognition_orchestrator.py tests/test_rc551_point_asr.py tests/test_rc700_recovery_stop.py tests/test_rc663_completion_pipeline.py tests/test_rc654_completion_checkpoint.py tests/test_rc649_completion_run.py
if errorlevel 1 exit /b 1
"%PY%" scripts\benchmark_rc1010_resume.py
exit /b %errorlevel%
