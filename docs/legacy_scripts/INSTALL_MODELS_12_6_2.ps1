# Explicit, interactive, CPU-friendly model installer. Run from the VNVoice directory.
param([ValidateSet('tiny','base','small','medium','large-v3-turbo','large-v3')][string]$Whisper='small', [switch]$SkipDownload)
$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
if (-not (Get-Command uv -ErrorAction SilentlyContinue)) { throw 'uv is required. Install uv first.' }
Write-Host 'VNVoice 12.6.2 model status:' -ForegroundColor Cyan
& uv run --no-sync vnvoice-models check
if ($LASTEXITCODE -ne 0) { throw 'Model diagnostics failed' }
if ($SkipDownload) { exit 0 }
Write-Host "Selected Whisper: $Whisper" -ForegroundColor Yellow
$answer=Read-Host 'Download this Whisper model from the Internet? [y/N]'
if ($answer -ne 'y' -and $answer -ne 'Y') { Write-Host 'Download skipped'; exit 0 }
& uv run --no-sync vnvoice-models install-whisper $Whisper
if ($LASTEXITCODE -ne 0) { throw 'Whisper model download failed' }
Write-Host 'VieNeu and speaker models require exact compatible repository IDs; see MODEL_SETUP_12_6_2.md' -ForegroundColor Yellow
