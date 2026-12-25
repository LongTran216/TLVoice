param([string]$Destination = "")
$ErrorActionPreference = 'Stop'
$project = $PSScriptRoot
$root = Split-Path $project -Parent
if (-not $Destination) { $Destination = Join-Path $root 'VNVoice_12_Offline_Payload.zip' }
$whisper = Join-Path $project 'models\whisper'
if (-not (Test-Path $whisper)) { throw 'No Whisper model directory. Download models first.' }
$models = Get-ChildItem $whisper -Directory | Where-Object { Test-Path (Join-Path $_.FullName 'model.bin') }
if (-not $models) { throw 'No complete Whisper model.bin. Cannot claim offline readiness.' }
$ffmpeg = Join-Path $root 'tools\ffmpeg\bin\ffmpeg.exe'
$ffprobe = Join-Path $root 'tools\ffmpeg\bin\ffprobe.exe'
if (-not (Test-Path $ffmpeg) -or -not (Test-Path $ffprobe)) { throw 'Bundled FFmpeg and FFprobe are required.' }
Write-Warning 'This is an offline ASSET payload, NOT a standalone portable runtime. Python and dependencies must be installed on target machine.'
$stage = Join-Path $env:TEMP ('vnvoice12_stage_' + [guid]::NewGuid().ToString('N'))
try {
 New-Item -ItemType Directory -Force (Join-Path $stage 'VNVoice\models\whisper'), (Join-Path $stage 'tools\ffmpeg\bin') | Out-Null
 foreach ($m in $models) { Copy-Item $m.FullName (Join-Path $stage 'VNVoice\models\whisper') -Recurse }
 Copy-Item $ffmpeg,(Join-Path $root 'tools\ffmpeg\bin\ffprobe.exe') (Join-Path $stage 'tools\ffmpeg\bin')
 Compress-Archive -Path (Join-Path $stage '*') -DestinationPath $Destination -Force
 Write-Host "Asset payload created: $Destination"
} finally { Remove-Item $stage -Recurse -Force -ErrorAction SilentlyContinue }
