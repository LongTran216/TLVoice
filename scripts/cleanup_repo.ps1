# Safely archive historical RC verify scripts and reports without deleting source code.
# Run from the repository root: pwsh ./scripts/cleanup_repo.ps1 [-DryRun]
param([switch]$DryRun)

$LegacyBatDir = Join-Path $PSScriptRoot "verify/legacy"
New-Item -ItemType Directory -Force -Path $LegacyBatDir | Out-Null

$KeepBats = @("INSTALL.bat", "VERIFY.bat", "VERIFY_ALL.bat", "VERIFY_GUI.bat", "VERIFY_PRODUCTION.bat")
Get-ChildItem -Path . -File -Filter "*.bat" | Where-Object {
    $_.Name -match "^(VERIFY|BENCHMARK)_RC\d+" -and ($KeepBats -notcontains $_.Name)
} | ForEach-Object {
    $dest = Join-Path $LegacyBatDir $_.Name
    if ($DryRun) {
        Write-Host "[DRY-RUN] Move $($_.Name) -> $dest"
    } else {
        Move-Item -Force -Path $_.FullName -Destination $dest
        Write-Host "Moved $($_.Name) -> scripts/verify/legacy/"
    }
}

Write-Host "Done. Tip: to slim down git clone size, archive old reports/ entries to a separate branch or GitHub Release."
