@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHONPATH=%CD%\src"
set "PATH=%CD%\tools\ffmpeg\bin;%CD%\tools\ffmpeg;%PATH%"
set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" (echo Run INSTALL.bat first & exit /b 1)
"%PY%" -m pytest -q tests/test_rc1020_workflow_commit.py tests/test_rc704_autonomous_director.py tests/test_rc705_self_verification.py tests/test_rc708_integrity.py tests/test_rc709_stabilization.py tests/test_rc710_task_plan.py tests/test_rc732_self_healing.py tests/test_rc744_reliability.py tests/test_rc197_batch_resume.py tests/test_rc734_workspace.py tests/test_rc725_production_quality.py tests/test_rc130_production_director.py tests/test_rc707_workflow.py tests/test_rc726_decision_core.py tests/test_autonomous_150.py tests/test_batch_158.py tests/test_production_151.py tests/test_rc230_production_optimization.py tests/test_rc294_production_hardening.py tests/test_rc500_production_hardening.py tests/test_rc755_production_validation.py tests/test_rc757_autonomous_recognition.py tests/test_rc820_autonomous_recognition.py tests/test_rc834_production_timing.py
exit /b %errorlevel%
