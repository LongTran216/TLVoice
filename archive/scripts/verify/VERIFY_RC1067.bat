@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHONPATH=%CD%\src"
set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" (echo Run INSTALL.bat first & exit /b 1)
"%PY%" tests\test_rc1067_dual_upgrade.py -v
if errorlevel 1 exit /b 1
if /i not "%~1"=="--full" exit /b 0
call VERIFY_RC1066.bat
if errorlevel 1 exit /b 1
"%PY%" -m pytest -q tests/test_rc149_pipeline_recovery.py tests/test_rc325_recognition_report.py tests/test_rc553_adaptive_main_recovery.py tests/test_rc554_acoustic_recovery.py tests/test_rc556_partial_coverage.py tests/test_rc557_partial_agreement.py tests/test_rc558_recovery_cost.py tests/test_rc559_weak_confirmation.py tests/test_rc579_recovery_handoff.py tests/test_rc585_recovery_evidence.py tests/test_rc587_recovery_priority.py tests/test_rc1041_autonomous_recognition.py tests/test_rc1061_recognition_director.py tests/test_rc1062_speech_completeness.py
exit /b %errorlevel%
