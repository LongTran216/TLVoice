$ErrorActionPreference='Stop'
$root=$PSScriptRoot
if (!(Test-Path (Join-Path $root 'pyproject.toml'))) { if(Test-Path (Join-Path $root 'VNVoice/pyproject.toml')) {$root=Join-Path $root 'VNVoice'} else {throw 'Copy script into VNVoice folder (or parent folder).'} }
Set-Location $root
if (!(Get-Command uv -ErrorAction SilentlyContinue)) { throw 'uv missing. Install from https://docs.astral.sh/uv/ then rerun.' }
Write-Host 'VNVoice 11.5 - repair dependencies' -ForegroundColor Cyan
& uv sync --python 3.11 --extra subtitle_offline
if($LASTEXITCODE -ne 0){throw 'Core / Whisper install failed'}
if($WithSpeaker){ & uv sync --python 3.11 --extra subtitle_offline --extra speaker_diarization; if($LASTEXITCODE -ne 0){Write-Warning 'Speaker extras failed; inspect compatibility.'} }
if($WithVieNeu){ & uv pip install --python .venv/Scripts/python.exe 'vieneu>=3.3.0'; if($LASTEXITCODE -ne 0){Write-Warning 'VieNeu installation failed; review package compatibility.'} }
$ff=(Get-Command ffmpeg -ErrorAction SilentlyContinue)
$fp=(Get-Command ffprobe -ErrorAction SilentlyContinue)
if (!$ff -or !$fp) {
 Write-Warning 'FFmpeg/FFprobe missing from PATH.'
 if(Get-Command winget -ErrorAction SilentlyContinue){
  Write-Host 'Attempting FFmpeg install via winget...' -ForegroundColor Yellow
  & winget install --id Gyan.FFmpeg -e --accept-source-agreements --accept-package-agreements
  if($LASTEXITCODE -ne 0){Write-Warning 'winget install failed; install FFmpeg manually.'}
 } else {Write-Warning 'winget unavailable; install FFmpeg manually.'}
 Write-Warning 'Restart PowerShell after FFmpeg installation to refresh PATH.'
}
Write-Host '=== Verification ===' -ForegroundColor Cyan
& uv run --no-sync python -c "from vnvoice.runtime_diagnostics import dependency_report; print(dependency_report())"
Write-Host 'Start: uv run --no-sync vnvoice' -ForegroundColor Green
Write-Warning 'If title says 10.8.4, check you launched the correct project directory and remaining hard-coded UI labels.'
