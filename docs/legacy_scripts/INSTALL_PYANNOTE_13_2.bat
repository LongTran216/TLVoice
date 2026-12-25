@echo off
setlocal EnableExtensions
cd /d "%~dp0"
where uv >nul 2>&1 || (echo [ERROR] uv is required & exit /b 1)
if not exist ".venv-pyannote\Scripts\python.exe" uv venv --python 3.11 .venv-pyannote || exit /b 1
set "PY=.venv-pyannote\Scripts\python.exe"
echo Installing optional pyannote engine in a separate CPU environment...
uv pip install --python "%PY%" "pyannote.audio>=4,<5" "torch" "torchaudio" || exit /b 1
uv pip check --python "%PY%" || exit /b 1
"%PY%" -c "from pyannote.audio import Pipeline; import torch; print('pyannote import OK',torch.__version__)" || exit /b 1
echo [OK] Optional engine installed. Next: INSTALL_MODELS_13_2.bat --model pyannote
exit /b 0
