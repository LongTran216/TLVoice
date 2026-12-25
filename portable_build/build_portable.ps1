param(
 [string]$FFmpegBin = "",
 [string]$Whisper = "small",
 [string]$VieNeuRepo = "",
 [switch]$SkipModelDownload,
 [switch]$SkipZip,
 [switch]$IncludeLocalASR,
 [switch]$OfflineBuild
)
$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
$project = (Get-Location).Path
$modelSource = Join-Path $project 'models'
if ($OfflineBuild) {
 $SkipModelDownload = $true
 $env:UV_OFFLINE = '1'
 $env:HF_HUB_OFFLINE = '1'
 $env:TRANSFORMERS_OFFLINE = '1'
 $env:HF_DATASETS_OFFLINE = '1'
 $env:VNVOICE_INSTALL_OFFLINE = '1'
 $env:UV_PYTHON_DOWNLOADS = 'never'
 Write-Host 'Offline build: uses only installed Python and local dependency/model cache; missing assets fail.'
}
if (-not (Get-Command uv -ErrorAction SilentlyContinue)) { throw 'uv not found in PATH' }
if (!(Test-Path -LiteralPath 'uv.lock' -PathType Leaf)) { throw 'Missing release uv.lock; prepare and validate dependencies with INSTALL.bat first.' }
& uv lock --check --python 3.11
if ($LASTEXITCODE -ne 0) { throw 'Stale or invalid release uv.lock; build will not resolve different dependencies.' }
Write-Host '1/5 Sync ALL required optional dependencies (once)'
$syncArgs = @('sync','--locked','--python','3.11','--extra','build','--extra','tts_vieneu','--extra','subtitle_offline','--extra','speaker_diarization','--extra','ocr','--extra','rapidocr')
if ($OfflineBuild) { $syncArgs += @('--offline','--no-python-downloads') }
& uv @syncArgs
if ($LASTEXITCODE -ne 0) { throw 'uv sync failed' }
$portableName = (& uv run --no-sync python portable_build/verify_portable.py --name)
if ($LASTEXITCODE -ne 0 -or $portableName -notmatch '^VNVoice_Studio_\d+_RC\d+$') { throw 'Invalid source release' }
$dist = Join-Path $project ('dist\' + $portableName)
# This build has not been validated for full Windows CPU offline inference.
if (-not $SkipModelDownload) {
 Write-Host '2/5 Download models (online build stage)'
 $argsList = @('run','--no-sync','python','portable_build/prepare_models.py','--root',$modelSource,'--whisper',$Whisper)
 if ($VieNeuRepo) { $argsList += @('--vieneu-repo',$VieNeuRepo) }
 & uv @argsList
 if ($LASTEXITCODE -ne 0) { throw 'Model download failed' }
}
foreach ($name in @('segmentation.onnx','embedding.onnx')) {
 $file = Join-Path $modelSource ('sherpa_onnx\' + $name)
 if (!(Test-Path $file -PathType Leaf) -or (Get-Item $file).Length -lt 1024) { throw "Missing Sherpa model: $file" }
}
if ($IncludeLocalASR) {
 $asrArgs = @('run','--no-sync','python','scripts/install_asr.py','--model','all')
 if ($SkipModelDownload) { $asrArgs += '--offline' }
 & uv @asrArgs
 if ($LASTEXITCODE -ne 0) { throw 'Local ASR preparation failed' }
}
if (-not $FFmpegBin -and (Test-Path (Join-Path $project 'tools/ffmpeg/bin/ffmpeg.exe'))) { $FFmpegBin = Join-Path $project 'tools/ffmpeg/bin' }
if (-not $FFmpegBin) { $ff = Get-Command ffmpeg -ErrorAction SilentlyContinue; if ($ff) { $FFmpegBin = Split-Path $ff.Source -Parent } }
if (-not $FFmpegBin -or -not (Test-Path (Join-Path $FFmpegBin 'ffmpeg.exe')) -or -not (Test-Path (Join-Path $FFmpegBin 'ffprobe.exe'))) { throw 'Provide -FFmpegBin with ffmpeg.exe and ffprobe.exe' }
uv run --no-sync python portable_build/verify_portable.py --models $project
if ($LASTEXITCODE -ne 0) { throw 'Incomplete local models' }
Write-Host '3/5 Build PyInstaller onedir'
$modules = @('PySide6','vieneu','onnxruntime','faster_whisper','ctranslate2','sherpa_onnx','rapidocr','pytesseract','stable_whisper','torch','torchaudio','transformers','tokenizers','safetensors','huggingface_hub','soundfile','keyring','av','librosa')
$pi = @('run','--no-sync','pyinstaller','--noconfirm','--clean','--onedir','--windowed','--name',$portableName,'--paths','src','--runtime-hook','portable_build/runtime_hook.py','--collect-data','vnvoice')
foreach ($module in $modules) { $pi += @('--collect-all',$module) }
$pi += 'run_vnvoice.py'
& uv @pi
if ($LASTEXITCODE -ne 0) { throw 'PyInstaller failed' }
Write-Host '4/5 Bundle models and FFmpeg'
New-Item -ItemType Directory -Force -Path (Join-Path $dist 'models'),(Join-Path $dist 'data'),(Join-Path $dist 'tools\ffmpeg\bin') | Out-Null
if (Test-Path $modelSource) { Get-ChildItem -LiteralPath $modelSource -Force | Where-Object { $_.Name -ne 'translation' } | Copy-Item -Destination (Join-Path $dist 'models') -Recurse -Force }
Get-ChildItem -LiteralPath $FFmpegBin -File | Where-Object {
 $_.Name -in @('ffmpeg.exe','ffprobe.exe') -or $_.Name -match '^(avcodec|avdevice|avfilter|avformat|avutil|postproc|swresample|swscale)(-\d+)?\.dll$'
} | Copy-Item -Destination (Join-Path $dist 'tools\ffmpeg\bin') -Force
$launcher = @'
@echo off
setlocal
cd /d "%~dp0"
set "HF_HOME=%~dp0models\hf_home"
set "HF_HUB_OFFLINE=1"
set "TRANSFORMERS_OFFLINE=1"
set "VNVOICE_FFMPEG_BIN=%~dp0tools\ffmpeg\bin"
set "PATH=%VNVOICE_FFMPEG_BIN%;%PATH%"
start "" "%~dp0__VNVOICE_EXECUTABLE__"
'@
$launcher.Replace('__VNVOICE_EXECUTABLE__', ($portableName + '.exe')) | Set-Content -Path (Join-Path $dist 'Start_VNVoice.bat') -Encoding ascii
Write-Host '5/5 Verify files'
if (Test-Path (Join-Path $project 'engines')) { Copy-Item (Join-Path $project 'engines') -Destination $dist -Recurse -Force }
if (Test-Path (Join-Path $project 'tools\tesseract')) { Copy-Item (Join-Path $project 'tools\tesseract') -Destination (Join-Path $dist 'tools') -Recurse -Force }
uv run --no-sync python portable_build/verify_portable.py $dist
if ($LASTEXITCODE -ne 0) { Write-Warning 'Static verification incomplete; check missing model files. No ZIP produced.'; exit 2 }
if (-not $SkipZip) {
 uv run --no-sync python portable_build/archive_portable.py $dist (Join-Path $project ($portableName + '_Portable_Candidate.zip'))
 if ($LASTEXITCODE -ne 0) { throw 'ZIP verification failed' }
}
Write-Host 'CANDIDATE ONLY. Test ALL AI functions without Internet before distribution.'
