# Read-only inventory; no downloads or recursive disk scan.
Write-Host '=== VNVoice local environment ==='
$env:Path="$env:USERPROFILE\.local\bin;$env:Path"
foreach ($name in @('uv','python','py','ffmpeg','ffprobe','tesseract','pdftoppm','pdfinfo','git')) {
    $cmd = Get-Command $name -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($cmd) { Write-Host "$name : $($cmd.Source)" } else { Write-Host "$name : not on PATH" }
}
$root = Split-Path $PSScriptRoot -Parent
$folders = @($env:VNVOICE_FFMPEG_BIN,$env:FFMPEG_BIN,"$root\tools\ffmpeg\bin","$root\ffmpeg\bin",'C:\ffmpeg\bin','D:\ffmpeg\bin','G:\ffmpeg\bin','D:\tool\ffmpeg\bin','C:\tools\ffmpeg\bin')
foreach ($folder in ($folders | Where-Object { $_ } | Select-Object -Unique)) {
    if ((Test-Path -LiteralPath "$folder\ffmpeg.exe" -ErrorAction SilentlyContinue) -and (Test-Path -LiteralPath "$folder\ffprobe.exe" -ErrorAction SilentlyContinue)) { Write-Host "FFmpeg pair found: $folder (validation during install)" }
}
foreach ($folder in @("$env:ProgramFiles\Tesseract-OCR","$root\engines\tesseract")) {
    if (Test-Path (Join-Path $folder 'tesseract.exe')) { Write-Host "Tesseract found: $folder" }
}
$python = Join-Path $root '.venv\Scripts\python.exe'
if (Test-Path $python) {
    & $python -c "import importlib.metadata as m; print('\n'.join(sorted(d.metadata['Name']+'=='+d.version for d in m.distributions() if d.metadata['Name'])))"
} else { Write-Host 'No project virtual environment yet.' }
