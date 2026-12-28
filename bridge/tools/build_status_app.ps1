# Builds dist\FL-Tune-Support.exe: the status window as one file that needs no Python.
#
# From the bridge folder, once:  .\.venv\Scripts\python.exe -m pip install -e ".[build]"
# Then:                          powershell -ExecutionPolicy Bypass -File .\tools\build_status_app.ps1
param([string]$Python = "")

$ErrorActionPreference = "Stop"
$bridge = Split-Path $PSScriptRoot
if (-not $Python) { $Python = Join-Path $bridge ".venv\Scripts\python.exe" }
$entry = Join-Path $PSScriptRoot "status_app.py"
$work = Join-Path $bridge "build\status-app"
& $Python -m PyInstaller --noconfirm --clean --onefile --windowed --log-level WARN `
    --name "FL-Tune-Support" --paths $bridge `
    --icon (Join-Path $bridge "fltune\data\fltune.ico") `
    --add-data "$(Join-Path $bridge 'fltune\fl\device_fltune.py');fltune\fl" `
    --add-data "$(Join-Path $bridge 'fltune\data\fltune.ico');fltune\data" `
    --add-data "$(Join-Path $bridge 'fltune\data\plugin_jobs.json');fltune\data" `
    --add-data "$(Join-Path $bridge 'fltune\data\go_to.json');fltune\data" `
    --add-data "$(Join-Path $bridge 'fltune\data\gear.json');fltune\data" `
    --add-data "$(Join-Path $bridge 'fltune\data\research_template.md');fltune\data" `
    --distpath (Join-Path $bridge "dist") --workpath $work --specpath $work $entry
if ($LASTEXITCODE -ne 0) { throw "The build failed (see above)." }
Get-Item (Join-Path $bridge "dist\FL-Tune-Support.exe") | Select-Object FullName, Length
