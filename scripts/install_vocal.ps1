$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
$base = Join-Path $PWD '.venv\Scripts\python.exe'
if (!(Test-Path $base)) { throw 'Run INSTALL.bat first.' }
& $base -m venv tools/vocal_env
if ($LASTEXITCODE) { throw 'venv failed' }
$python = Join-Path $PWD 'tools\vocal_env\Scripts\python.exe'
& $python -m pip install 'torch==2.5.1' 'torchaudio==2.5.1' --index-url https://download.pytorch.org/whl/cpu
if ($LASTEXITCODE) { throw 'CPU torch installation failed' }
& $python -m pip install 'demucs==4.0.1' 'numpy<2' 'soundfile>=0.12'
if ($LASTEXITCODE) { throw 'Demucs installation failed' }
New-Item -ItemType Directory -Force models/demucs | Out-Null
# The released single-model signature; use upstream trusted model only.
$weights = 'models/demucs/955717e8-8726e21a.th'
if (!(Test-Path $weights)) {
  Invoke-WebRequest -UseBasicParsing 'https://dl.fbaipublicfiles.com/demucs/hybrid_transformer/955717e8-8726e21a.th' -OutFile "$weights.part"
  if (!( (Get-FileHash "$weights.part" -Algorithm SHA256).Hash.ToLower().StartsWith('8726e21a'))) { Remove-Item "$weights.part"; throw 'Model checksum mismatch' }
  Move-Item "$weights.part" $weights
}
if (!((Get-FileHash $weights -Algorithm SHA256).Hash.ToLower().StartsWith('8726e21a'))) { throw 'Existing model checksum mismatch' }
"models: ['955717e8']" | Set-Content -Encoding ASCII models/demucs/htdemucs.yaml
& $python -c "import demucs.separate; from demucs.pretrained import get_model; from pathlib import Path; get_model('htdemucs', repo=Path('models/demucs')); print('Local model load OK')"
if ($LASTEXITCODE) { throw 'Demucs preflight failed' }
Write-Host 'Vocal engine installed. Real inference is not yet verified.'
