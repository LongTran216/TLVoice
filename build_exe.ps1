$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
uv sync --extra build
uv run pyinstaller --noconfirm --windowed --name VNVoice `
  --paths src --collect-all vieneu --collect-all onnxruntime `
  --collect-all PySide6 run_vnvoice.py
Write-Host "Build output: dist\VNVoice. Test on a clean Windows machine before distribution."
