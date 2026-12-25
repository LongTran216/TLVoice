# Run from VNVoice project root. Optional components only; never upgrades the primary .venv implicitly.
param(
  [ValidateSet('asr','speaker','alignment','tts','advanced-speaker','all')][string]$Component = 'asr',
  [switch]$DryRun
)
$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root
$Py = Join-Path $Root '.venv\Scripts\python.exe'
if (!(Test-Path $Py)) { throw 'Missing .venv\Scripts\python.exe. Install the base project first.' }
$packages = @{
  'asr' = @('faster-whisper>=1.1')
  'speaker' = @('speechbrain>=1.0','scikit-learn>=1.3')
  'alignment' = @('stable-ts')
  'tts' = @('vieneu>=3.3.0')
  'advanced-speaker' = @('pyannote.audio')
}
$targets = if ($Component -eq 'all') { @('asr','speaker','alignment','tts') } else { @($Component) }
foreach ($target in $targets) {
  Write-Host "Component: $target"
  if ($DryRun) { Write-Host ('uv pip install --python "' + $Py + '" ' + ($packages[$target] -join ' ')); continue }
  # Deliberately do not install incompatible torch stacks automatically.
  if ($target -in @('speaker','advanced-speaker','tts')) {
    Write-Warning 'This component may change torch/torchaudio. Install only after making a .venv backup or using an isolated environment.'
    continue
  }
  & uv pip install --python $Py @($packages[$target])
  if ($LASTEXITCODE -ne 0) { throw "Installation failed: $target" }
}
Write-Host 'Run: uv run --no-sync vnvoice-engine-check --json'
