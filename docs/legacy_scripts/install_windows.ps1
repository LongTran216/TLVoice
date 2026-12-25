# VNVoice Studio 6.6 Windows x64 installer. Run from project directory.
param(
    [switch]$WithDiarization,
    [switch]$WithOCR,
    [switch]$WithBuild,
    [switch]$WithTests
)
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
    throw 'Khong tim thay uv. Cai dat uv: https://docs.astral.sh/uv/getting-started/installation/'
}
$extras = @('--extra', 'subtitle_offline')
if ($WithDiarization) { $extras += @('--extra','speaker_diarization') }
if ($WithOCR) { $extras += @('--extra','ocr') }
if ($WithBuild) { $extras += @('--extra','build') }
if ($WithTests) { $extras += @('--extra','test') }
Write-Host 'Dang cai dat Python 3.11 va cac thu vien VNVoice...' -ForegroundColor Cyan
& uv sync --python 3.11 @extras
if ($LASTEXITCODE -ne 0) { throw 'uv sync that bai. Xem loi phu thuoc o phia tren.' }
Write-Host 'Kiem tra FFmpeg / FFprobe:' -ForegroundColor Cyan
foreach ($name in @('ffmpeg','ffprobe')) {
    $found = Get-Command $name -ErrorAction SilentlyContinue
    if ($found) { Write-Host "$name : $($found.Source)" -ForegroundColor Green }
    else { Write-Warning "$name chua co trong PATH. Can cai FFmpeg Windows va them thu muc bin vao PATH." }
}
Write-Host 'Hoan tat. Khoi dong: uv run --no-sync vnvoice' -ForegroundColor Green
Write-Warning 'VieNeu TTS khong duoc cai mac dinh: kaldi-native-fbank hien khong co wheel phu hop Windows x64. Khong ep cai tts_vieneu.'
if ($WithOCR) { Write-Warning 'OCR can cai them Tesseract va Poppler ngoai Python.' }
