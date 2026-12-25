# install.ps1 - Sync device_fltune.py from this repo to FL Studio's Hardware folder.
#
# Run from anywhere:
#   cd C:\path\to\FL-Studio-MCP-Tool\bridge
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

$shortcut = Join-Path ([Environment]::GetFolderPath("Programs")) "FL Tune Support.lnk"
try {
    $link = (New-Object -ComObject WScript.Shell).CreateShortcut($shortcut)
    $link.TargetPath = Join-Path $PSScriptRoot ".venv\Scripts\fltune-status.exe"
    $link.WorkingDirectory = $PSScriptRoot
    $link.IconLocation = Join-Path $PSScriptRoot "app\data\fltune.ico"
    $link.Description = "Shows whether FL Studio is ready for your AI app"
    $link.Save()
    Write-Host "Added 'FL Tune Support' to the Start menu." -ForegroundColor Green
} catch {
    Write-Host "Could not add the Start menu shortcut: $_" -ForegroundColor Yellow
}
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Cyan
Write-Host "  1. Create a loopMIDI port named FLTune-Midi and leave loopMIDI running."
Write-Host "  2. Restart FL Studio, then open Options > MIDI settings."
Write-Host "  3. Enable the FLTune-Midi input and set its Controller type to 'FLTune Support'."
Write-Host "  4. Open 'FL Tune Support' from the Start menu. Its lights show what is ready."
Write-Host "Full instructions: $(Join-Path (Split-Path $PSScriptRoot) 'docs\setup.md')"
