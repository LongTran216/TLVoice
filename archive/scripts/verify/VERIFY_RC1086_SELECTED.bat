@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Missing project environment. Run INSTALL.bat first.
    exit /b 1
)
set "PYTHONPATH=%CD%\src"
set "QT_QPA_PLATFORM=offscreen"
set "HF_HUB_OFFLINE=1"
set "TRANSFORMERS_OFFLINE=1"
set "HF_HUB_DISABLE_TELEMETRY=1"
".venv\Scripts\python.exe" -m pytest -q tests/test_rc1086_selected_recovery.py tests/test_rc574_edit_recovery.py tests/test_rc656_recovery_workspace.py tests/test_rc692_workspace_repair.py
if errorlevel 1 exit /b 1
for %%S in (1 1.25 1.5 1.75 2) do (
    set "QT_SCALE_FACTOR=%%S"
    ".venv\Scripts\python.exe" scripts\verify_rc1086_selected_ui.py
    if errorlevel 1 exit /b 1
)
echo Selected recovery and Qt checks passed. This is not production certification.
exit /b 0
