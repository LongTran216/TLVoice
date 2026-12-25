param([switch]$WithDiarization,[switch]$WithOCR,[switch]$SkipTests)
$ErrorActionPreference='Stop'
$root=$PSScriptRoot
if (-not (Test-Path (Join-Path $root 'pyproject.toml'))) {
  if (Test-Path (Join-Path $root 'VNVoice\pyproject.toml')) { $root=Join-Path $root 'VNVoice' }
  else { throw 'Khong tim thay pyproject.toml. Dat script trong thu muc VNVoice hoac thu muc cha cua VNVoice.' }
}
Set-Location $root
Write-Host '=== VNVoice Studio 11.5 Installation ===' -ForegroundColor Cyan
if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
  Write-Host 'Dang cai uv...' -ForegroundColor Yellow
  irm https://astral.sh/uv/install.ps1 | iex
  $env:PATH="$env:USERPROFILE\.local\bin;$env:PATH"
}
if (-not (Get-Command uv -ErrorAction SilentlyContinue)) { throw 'Khong the cai/nhan dien uv. Cai thu cong tai https://docs.astral.sh/uv/' }
$extras=@('--extra','subtitle_offline','--extra','test')
if ($WithDiarization) { $extras+=@('--extra','speaker_diarization') }
if ($WithOCR) { $extras+=@('--extra','ocr') }
Write-Host 'Dang cai Python 3.11 va dependencies...' -ForegroundColor Cyan
& uv sync --python 3.11 @extras
if ($LASTEXITCODE -ne 0) { throw 'Cai dat that bai. Vui long xem thong bao loi.' }
foreach ($name in @('ffmpeg','ffprobe')) {
  $found=Get-Command $name -ErrorAction SilentlyContinue
  if ($found) { Write-Host "$name : $($found.Source)" -ForegroundColor Green }
  else { Write-Warning "$name khong co trong PATH. Can cai FFmpeg va FFprobe de xu ly video." }
}
if (-not $SkipTests) {
  Write-Host 'Dang chay kiem thu 11.5...' -ForegroundColor Cyan
  & uv run --no-sync python -m pytest -q tests/test_v115_core.py
  if ($LASTEXITCODE -ne 0) { Write-Warning 'Kiem thu chua dat. Khong nen su dung cho du an quan trong truoc khi xu ly loi.' }
}
$launcher=Join-Path $root 'START_VNVOICE_11_5.bat'
@'
@echo off
cd /d "%~dp0"
uv run --no-sync vnvoice
if errorlevel 1 pause
'@ | Set-Content -Path $launcher -Encoding ASCII
Write-Host "Hoan tat. Khoi dong bang: $launcher" -ForegroundColor Green
Write-Warning 'VieNeu TTS khong duoc cai mac dinh theo cau hinh Windows cua ma nguon; can xu ly rieng neu muon su dung.'
Write-Host 'Chay: uv run --no-sync vnvoice' -ForegroundColor Cyan
