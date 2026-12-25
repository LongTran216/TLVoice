param([switch]$Build,[switch]$OCR,[switch]$NoOCR,[switch]$RefreshLock,[switch]$Models,[switch]$FullTests,[switch]$Offline,[switch]$ScanOnly,[switch]$DependenciesOnly,[switch]$SkipVieNeu,[switch]$AllModels,[string]$ImportRoot,[switch]$VerifyOnly)
$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
New-Item -ItemType Directory -Force reports | Out-Null
$log = Join-Path $PWD ('reports/install-'+(Get-Date -Format 'yyyyMMdd-HHmmss')+'.log')
$stage = 'startup'
$lock = $null
$transcript = $false
$statePath = Join-Path $PWD 'reports/install-state.json'
function State([string]$status,[string]$detail='') {
  $record = @{pid=$PID; stage=$script:stage; status=$status; detail=$detail; log=$log; updated=(Get-Date -Format o)}
  $tmp = "$statePath.$PID.tmp"
  $record | ConvertTo-Json | Set-Content -LiteralPath $tmp -Encoding UTF8
  Move-Item -LiteralPath $tmp -Destination $statePath -Force
}
function Stage([string]$name) {
  $script:stage = $name
  Write-Host "`n=== $name ===" -ForegroundColor Cyan
  State 'RUNNING'
}

function Run($exe,[string[]]$arguments) { & $exe @arguments; if ($LASTEXITCODE -ne 0) { throw "$exe failed ($LASTEXITCODE)" } }
function Find-LocalUv {
  $cmd = Get-Command uv.exe -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
  if ($cmd) { return $cmd.Source }
  $candidates = @((Join-Path $PWD 'tools/uv/uv.exe'), (Join-Path $env:USERPROFILE '.local/bin/uv.exe'), (Join-Path $env:USERPROFILE '.cargo/bin/uv.exe'))
  if ($env:LOCALAPPDATA) {
    $candidates += (Join-Path $env:LOCALAPPDATA 'Microsoft/WinGet/Links/uv.exe')
    $packages = Join-Path $env:LOCALAPPDATA 'Microsoft/WinGet/Packages'
    $candidates += @(Get-ChildItem -LiteralPath $packages -Directory -Filter 'astral-sh.uv*' -ErrorAction SilentlyContinue | ForEach-Object { Join-Path $_.FullName 'uv.exe' })
  }
  foreach ($candidate in $candidates) { if (Test-Path -LiteralPath $candidate -PathType Leaf) { return $candidate } }
  return $null
}
try {
 try { $lock = [IO.File]::Open((Join-Path $PWD 'reports/install.lock'), 'OpenOrCreate', 'ReadWrite', 'None') }
 catch { Write-Host 'Another installer owns this directory or lock cannot be opened.'; exit 1 }
 Start-Transcript -Path $log
 $transcript = $true
 $env:PYTHONUNBUFFERED='1'
 $env:PYTHONPATH=Join-Path $PWD 'src'
 if ($AllModels) { $OCR=$true; $FullTests=$true; if ($NoOCR -or $DependenciesOnly -or $SkipVieNeu) { throw 'AllModels conflicts with partial install options' } }
 if ($VerifyOnly) {
   Stage 'Offline verification of existing environment'
   $py=Join-Path $PWD '.venv\Scripts\python.exe'
   $env:VNVOICE_INSTALL_OFFLINE='1'
   $env:HF_HUB_OFFLINE='1'
   $env:TRANSFORMERS_OFFLINE='1'
   $ffbin = & $py -c 'from vnvoice.runtime_diagnostics import configure_ffmpeg; print(configure_ffmpeg())'
   if ($LASTEXITCODE -ne 0 -or !$ffbin -or !(Test-Path -LiteralPath $ffbin -PathType Container)) { throw 'Cannot resolve validated FFmpeg folder' }
   $env:VNVOICE_FFMPEG_BIN=$ffbin
   $env:Path="$ffbin;$env:Path"
   Run $py @('-u','scripts/verify_install.py')
   $failed=@()
   foreach ($check in @('ASR','Tesseract','Poppler','RapidOCR','Tests')) {
     $arguments=switch ($check) {
       'ASR' { '-u','scripts/install_asr.py','--model','all','--offline' }
       'Tesseract' { '-m','vnvoice.ocr_setup','--profile','fast','--language','chi_sim+eng+vie','--offline' }
       'Poppler' { '-m','vnvoice.poppler_setup','--offline' }
       'RapidOCR' { '-m','vnvoice.rapid_setup','--offline' }
       'Tests' { '-m','pytest','-q' }
     }
     try { Run $py $arguments } catch { $failed+=$check; Write-Warning "${check}: $_" }
   }
   if ($failed.Count) { State 'PARTIAL' ($failed -join ', '); exit 2 }
   State 'VERIFIED' 'Core, optional engines and regression; VieNeu inference not verified offline'; return
 }
 Stage '1/8 Environment and uv'
 if (-not [Environment]::Is64BitOperatingSystem) { throw 'Windows x64 required' }
 if ($ScanOnly) {
   & (Join-Path $PSScriptRoot 'scan_environment.ps1'); State 'SCAN_ONLY'; return
 }
 if ($Offline) {
   if ($RefreshLock) { throw 'Offline installation cannot refresh the dependency lock.' }
   if (!(Test-Path -LiteralPath 'uv.lock' -PathType Leaf)) {
     throw 'Offline installation requires the exact release uv.lock. Prepare it on a connected Windows 11/Python 3.11 machine before transferring the payload.'
   }
   $env:UV_OFFLINE='true'; $env:VNVOICE_INSTALL_OFFLINE='1'
 }
 $env:UV_LINK_MODE='copy'
 Remove-Item Env:UV_NATIVE_TLS -ErrorAction SilentlyContinue
 $env:UV_SYSTEM_CERTS='true'
 $env:PYTHONUTF8='1'
 $env:Path="$env:USERPROFILE\.local\bin;$env:Path"
 $uv=Find-LocalUv
 if (!$uv) {
   if ($Offline) { throw 'uv missing; offline mode cannot download it' }
   $installer=Join-Path $env:TEMP ('vnvoice-uv-'+[guid]::NewGuid()+'.ps1')
   try { Invoke-WebRequest -UseBasicParsing https://astral.sh/uv/install.ps1 -OutFile $installer; Run 'powershell.exe' @('-NoProfile','-ExecutionPolicy','Bypass','-File',$installer) } finally { Remove-Item $installer -ErrorAction SilentlyContinue }
 }
 $env:Path="$env:USERPROFILE\.local\bin;$env:Path"
 $uv=Find-LocalUv
 if (!$uv) { throw "Cannot locate uv.exe after installation" }
 $uvDir=Split-Path $uv -Parent
 $env:Path="$uvDir;$env:Path"
 try {
   $userPath=[Environment]::GetEnvironmentVariable('Path','User')
   if (($userPath -split ';') -notcontains $uvDir) {
     [Environment]::SetEnvironmentVariable('Path', ((@($userPath,$uvDir) | Where-Object { $_ }) -join ';'),'User')
   }
 } catch { Write-Warning "Cannot persist uv PATH: $_" }
 Write-Host 'Existing PowerShell sessions may need: $env:Path="$env:USERPROFILE\.local\bin;$env:Path"' 
 Run $uv @('--version')
 Stage '2/8 Python 3.11'
 & $uv python find 3.11 --no-python-downloads
 if ($LASTEXITCODE -ne 0) {
   if ($Offline) { throw 'Python 3.11 missing in offline mode' }
   Run $uv @('python','install','3.11')
 } else { Write-Host 'Existing Python 3.11 found; reuse' }
 & (Join-Path $PSScriptRoot 'scan_environment.ps1')
 Stage '3/8 Dependency resolution and sync'
 if ($RefreshLock -or !(Test-Path -LiteralPath 'uv.lock' -PathType Leaf)) {
   if ($Offline) { throw 'Offline installation must not resolve dependencies.' }
   Run $uv @('lock','--python','3.11')
 } else {
   & $uv lock --check --python 3.11
   if ($LASTEXITCODE -ne 0) {
     throw 'Existing uv.lock is stale or invalid. Do not silently change the release environment. For source development only, run INSTALL.bat -RefreshLock while connected.'
   }
 }
 $sync=@('sync','--locked','--python','3.11','--extra','tts_vieneu','--extra','subtitle_offline','--extra','speaker_diarization','--extra','test')
 if ($AllModels -or (Test-Path .venv/Lib/site-packages/rapidocr)) { $sync+=@('--extra','rapidocr') }
 if ($Build) { $sync+=@('--extra','build') }
 if (!$NoOCR -or $OCR) { $sync+=@('--extra','ocr') }
 Write-Host "Syncing packages; existing environment and uv cache are reused."
 Run $uv $sync
 Write-Host 'Dependency sync finished.'
 Stage '4/8 Dependency verification'
 $py=Join-Path $PWD '.venv\Scripts\python.exe'
 Run $uv @('pip','check','--python',$py)
 Stage '5/8 FFmpeg'
 Run $py @('-u','scripts/ffmpeg_manager.py')
 $ffbin = & $py -c 'from vnvoice.runtime_diagnostics import configure_ffmpeg; print(configure_ffmpeg())'
 if ($LASTEXITCODE -ne 0 -or !$ffbin -or !(Test-Path -LiteralPath $ffbin -PathType Container)) { throw 'Cannot resolve validated FFmpeg folder' }
 $env:VNVOICE_FFMPEG_BIN = $ffbin
 $env:Path = "$ffbin;$env:Path"
 Run (Join-Path $ffbin 'ffmpeg.exe') @('-version')
 Run (Join-Path $ffbin 'ffprobe.exe') @('-version')
 Stage '6/8 OCR tools and engine imports'
 if ($OCR -and !$NoOCR) {
   $ocrArgs=@('-m','vnvoice.ocr_setup','--profile','fast','--language','chi_sim+eng+vie')
   if ($Offline) { $ocrArgs+='--offline' }
   Run $py $ocrArgs
 } else { Write-Host 'Optional video OCR: run INSTALL_OCR.bat or use INSTALL.bat -OCR' }
 Run $py @('-u','scripts/verify_install.py')
 Stage '7/8 Default models'
 $modelExit=0
 if ($ImportRoot) { $env:VNVOICE_MODEL_SEARCH_ROOTS=$ImportRoot }
 if (!$DependenciesOnly) {
   $modelArgs=@('-u','scripts/prepare_default_models.py')
   if ($Offline) { $modelArgs+='--offline' }
   if ($SkipVieNeu) { $modelArgs+='--skip-vieneu' }
   if ($AllModels) { $modelArgs+='--turbo' }
   & $py @modelArgs
   $modelExit=$LASTEXITCODE
 }
 if ($AllModels) {
   $optionalFailures=@()
   $asrArgs=@('-u','scripts/install_asr.py','--model','all')
   if ($Offline) { $asrArgs+='--offline' }
   if ($ImportRoot) { $env:VNVOICE_MODEL_SEARCH_ROOTS=$ImportRoot; $asrArgs+=@('--import-root',$ImportRoot) }
   $popplerArgs=@('-m','vnvoice.poppler_setup')
   $rapidArgs=@('-m','vnvoice.rapid_setup')
   if ($Offline) { $popplerArgs+='--offline'; $rapidArgs+='--offline' }
   foreach ($component in @('Independent ASR','Poppler','RapidOCR')) {
     Stage "7/8 $component"
     $arguments=switch ($component) { 'Independent ASR' { $asrArgs }; 'Poppler' { $popplerArgs }; 'RapidOCR' { $rapidArgs } }
     try { Run $py $arguments } catch { $optionalFailures+= $component; Write-Warning "${component}: $_" }
   }
   if ($optionalFailures.Count) { $modelExit=2; Write-Warning ('Incomplete: '+($optionalFailures -join ', ')) }
 }
 Stage '8/8 Final verification' 
 if ($FullTests) { Run $py @('-m','pytest','-q') }
 if ($DependenciesOnly) { Write-Host 'PARTIAL: dependencies only; model readiness not checked'; State 'PARTIAL' 'Dependencies only'; exit 2 }
 if ($modelExit -ne 0) { Write-Warning 'Model preparation incomplete; see installer log and reports/model_readiness.json'; State 'PARTIAL' 'Model readiness incomplete'; exit $modelExit }
 State 'COMPLETE'
 Write-Host 'Default model smoke checks passed (not accuracy or production acceptance).' 
} catch {
 Write-Host "INSTALL FAILED at $stage : $_" -ForegroundColor Red
 if ($lock) { try { State 'FAILED' "$($_.Exception.Message)" } catch { Write-Warning 'Could not write status file' } }
 exit 1
} finally {
 if ($transcript) { Stop-Transcript; Write-Host "Log: $log" }
 if ($lock) { $lock.Dispose() }
}
