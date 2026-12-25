param([string]$Output = '.\VNVoice_Portable_Offline')
$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
$python = Join-Path $root '.venv\Scripts\python.exe'
if (!(Test-Path $python)) { throw 'Missing local Python runtime .venv. Install dependencies before building.' }
$ffmpeg = Join-Path $root 'tools\ffmpeg\bin\ffmpeg.exe'
if (!(Test-Path $ffmpeg)) { throw 'Missing FFmpeg in tools\ffmpeg\bin\ffmpeg.exe' }
$models = Join-Path $root 'models'
if (!(Test-Path $models)) { throw 'Missing models directory. Download all required models with consent first.' }
$whisper = @(Get-ChildItem (Join-Path $models 'whisper') -Directory -ErrorAction SilentlyContinue | Where-Object { Test-Path (Join-Path $_.FullName 'model.bin') })
if ($whisper.Count -eq 0) { throw 'No usable Whisper model found' }
if (Test-Path $Output) { throw 'Output exists. Choose an empty directory to avoid overwriting data.' }
New-Item -ItemType Directory -Path $Output | Out-Null
Copy-Item -Path (Join-Path $root '*') -Destination $Output -Recurse -Force -Exclude '*.pyc','__pycache__','.pytest_cache'
# Remove retired translation assets from the new output only.
foreach ($relative in @('models\translation','tools\translation','tools\llama_cpp')) {
 $obsolete = Join-Path $Output $relative
 if (Test-Path -LiteralPath $obsolete) { Remove-Item -LiteralPath $obsolete -Recurse -Force }
}
@'
@echo off
set "VNVOICE_PORTABLE_ROOT=%~dp0"
set "HF_HUB_OFFLINE=1"
set "TRANSFORMERS_OFFLINE=1"
set "HF_DATASETS_OFFLINE=1"
"%~dp0.venv\Scripts\python.exe" -m vnvoice
'@ | Set-Content (Join-Path $Output 'START_PORTABLE.bat') -Encoding ascii
Write-Host 'Portable candidate copied. This is NOT a clean-Windows certification.'
Write-Host 'Verify all engines offline on a Windows machine without Python installed.'
