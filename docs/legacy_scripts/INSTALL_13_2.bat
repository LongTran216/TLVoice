@echo off
setlocal EnableExtensions
cd /d "%~dp0"
where uv >nul 2>&1 || (echo [ERROR] uv is required: https://docs.astral.sh/uv/ & exit /b 1)
if not exist ".venv\Scripts\python.exe" (
  uv venv --python 3.11 .venv || exit /b 1
)
set "PY=.venv\Scripts\python.exe"
echo [1/4] Installing core, ASR, speaker and TTS (no forced torch downgrade)...
uv pip install --python "%PY%" -e ".[tts_vieneu,subtitle_offline,speaker_diarization]" "stable-ts" || exit /b 1
echo [2/4] Checking installed dependencies...
uv pip check --python "%PY%" || exit /b 1
echo [3/4] Checking package presence...
"%PY%" scripts\verify_dependencies_13_1_1.py || exit /b 1
echo [4/4] Done. Run INSTALL_MODELS_13_2.bat --model speechbrain
exit /b 0
