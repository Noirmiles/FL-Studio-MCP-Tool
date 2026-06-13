# install.ps1 — Sync device_fltune.py from this repo to FL Studio's Hardware folder.
#
# Run from anywhere:
#   cd C:\path\to\FLTuneSupport\bridge
#   .\install.ps1
#
# Then restart FL Studio so it picks up the new script.

$ErrorActionPreference = "Stop"

$src = Join-Path $PSScriptRoot "fl\device_fltune.py"
$flHardware = Join-Path $env:USERPROFILE "Documents\Image-Line\FL Studio\Settings\Hardware"
$dstDir = Join-Path $flHardware "FLTune Support"
$dst = Join-Path $dstDir "device_fltune.py"

if (-not (Test-Path -LiteralPath $src)) {
    throw "Source not found: $src. Run this script from the bridge\ folder."
}
if (-not (Test-Path -LiteralPath $flHardware)) {
    throw "FL Studio Hardware folder not found at $flHardware. Is FL Studio installed for this Windows user?"
}
if (-not (Test-Path -LiteralPath $dstDir)) {
    New-Item -ItemType Directory -Path $dstDir | Out-Null
    Write-Host "Created folder: $dstDir"
}

Copy-Item -LiteralPath $src -Destination $dst -Force
Write-Host ""
Write-Host "Installed: $dst" -ForegroundColor Green

Write-Host ""
Write-Host "Installing Python dependencies for the bridge app..." -ForegroundColor Cyan
pip install pyaudiowpatch librosa pyloudnorm soundfile numpy scipy
Write-Host "Python dependencies installed." -ForegroundColor Green
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Cyan
Write-Host "  1. Restart FL Studio (a fresh launch is required - reopening MIDI settings is not enough)."
Write-Host "  2. Ctrl+F10 -> MIDI settings."
Write-Host "  3. Enable a MIDI Input port (use loopMIDI if you don't have a physical controller - see fl\INSTALL.md)."
Write-Host "  4. In the Controller type dropdown for that input, select 'FLTune Support'."
Write-Host "  5. View -> Script output should show: [FLTune] file-IPC bridge ready in: ..."
