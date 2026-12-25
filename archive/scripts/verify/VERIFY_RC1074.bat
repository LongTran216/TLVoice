@echo off
setlocal
cd /d "%~dp0"
set "PYTHONPATH=%CD%\src"
if not exist .venv\Scripts\python.exe (echo Run INSTALL.bat first & exit /b 1)
.venv\Scripts\python.exe -m pytest -q tests\test_rc1074_narrative_transport.py tests\test_rc1072_story_budget_resume.py tests\test_rc1066_narrative_v2.py tests\test_rc1072_story_context_recovery.py tests\test_rc1072_story_quality_metrics.py
if errorlevel 1 exit /b 1
call VERIFY_RC1073.bat
exit /b %errorlevel%
