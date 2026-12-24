# install.ps1 - Sync device_fltune.py from this repo to FL Studio's Hardware folder.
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
Write-Host "Installing the MCP server and its Python packages..." -ForegroundColor Cyan
$venvPython = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $venvPython)) {
    python -m venv (Join-Path $PSScriptRoot ".venv")
}
& $venvPython -m pip install --only-binary=:all: -e "$($PSScriptRoot)[audio]"
if ($LASTEXITCODE -ne 0) { throw "Installing the Python packages failed (see above)." }
Write-Host "Python dependencies installed." -ForegroundColor Green
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Cyan
Write-Host "  1. Create a loopMIDI port named FLTune-Midi and leave loopMIDI running."
Write-Host "  2. Restart FL Studio, then open Options > MIDI settings."
Write-Host "  3. Enable the FLTune-Midi input and set its Controller type to 'FLTune Support'."
Write-Host "  4. View > Script output should show an [FLTune] line with 'bridge ready'."
Write-Host "Full instructions: $(Join-Path (Split-Path $PSScriptRoot) 'docs\setup.md')"
