# install.ps1 - For contributors: installs the server from this copy of the code.
# Everyone else: see docs\setup.md.
#
#   cd C:\path\to\FL-Studio-MCP-Tool\bridge
#   powershell -ExecutionPolicy Bypass -File .\install.ps1

$ErrorActionPreference = "Stop"
$scripts = Join-Path $PSScriptRoot ".venv\Scripts"
$venvPython = Join-Path $scripts "python.exe"
if (-not (Test-Path -LiteralPath $venvPython)) {
    python -m venv (Join-Path $PSScriptRoot ".venv")
}
# Up to 0.1.4 the package had another name but the same programs.
& $venvPython -m pip uninstall -y -q fltune-support
& $venvPython -m pip install --only-binary=:all: -e $PSScriptRoot
if ($LASTEXITCODE -ne 0) { throw "Installing the Python packages failed (see above)." }
& (Join-Path $scripts "fl-studio-mcp-tool.exe") setup
if ($LASTEXITCODE -ne 0) { throw "Setting up FL Studio failed (see above)." }
