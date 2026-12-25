@echo off
setlocal EnableExtensions
cd /d "%~dp0"
where uv >nul 2>&1 || (echo [ERROR] uv not found. Install from https://docs.astral.sh/uv/ & exit /b 1)
if not exist ".venv\Scripts\python.exe" (
  uv venv --python 3.11 .venv || exit /b 1
)
set "PY=.venv\Scripts\python.exe"
echo [1/5] Installing VNVoice application...
uv pip install --python "%PY%" -e . || exit /b 1
echo [2/5] Installing ASR, speaker, alignment and media dependencies...
uv pip install --python "%PY%" "faster-whisper>=1.1" "speechbrain>=1.0" "scikit-learn>=1.3" "stable-ts" "soundfile>=0.12" || exit /b 1
echo [3/5] Installing VieNeu TTS (previously omitted)...
uv pip install --python "%PY%" -e ".[tts_vieneu]" || exit /b 1
echo [4/5] Checking package dependencies...
uv pip check --python "%PY%" || exit /b 1
echo [5/5] Checking modules...
"%PY%" scripts\verify_dependencies_13_1_1.py || exit /b 1
echo [OK] Libraries installed. Download weights with INSTALL_MODELS_13_1.bat.
exit /b 0
