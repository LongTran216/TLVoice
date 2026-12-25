@echo off
setlocal
cd /d "%~dp0"
set "PYTHONPATH=%CD%\src"
if not exist .venv\Scripts\python.exe (echo Run INSTALL.bat first & exit /b 1)
.venv\Scripts\python.exe -m pytest -q tests\test_rc1073_consolidated.py tests\test_rc649_completion_run.py tests\test_rc663_completion_pipeline.py tests\test_rc700_recovery_stop.py tests\test_rc1073_acoustic_batch.py tests\test_rc842_local_acoustic_views.py tests\test_rc823_acoustic_strategy.py tests\test_rc1073_recovery_admission.py tests\test_rc703_adaptive_recovery_plan.py tests\test_rc1073_completion_index.py tests\test_rc1073_visual_gate.py tests\test_rc151_smart_hybrid.py tests\test_rc1072_hybrid_graph.py tests\test_rc1072_hybrid_safety.py
if errorlevel 1 exit /b 1
call VERIFY_RC1072.bat
exit /b %errorlevel%
