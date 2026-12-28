"""`fl-studio-mcp-tool setup`: puts the script in FL Studio and the status window in the Start menu."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path
from typing import Optional

from fltune import status
from fltune.fl_client import FLClient

ICON = Path(__file__).parent / "data" / "fltune.ico"
SHORTCUT = "FL Tune Support.lnk"
NEXT_STEPS = """
Next steps:
  1. Create a loopMIDI port named FLTune-Midi and leave loopMIDI running.
  2. Restart FL Studio, then open Options > MIDI settings.
  3. Enable the FLTune-Midi input and set its Controller type to 'FLTune Support'.
  4. Connect your AI app.
Full instructions: https://github.com/Noirmiles/FL-Studio-MCP-Tool/blob/main/docs/setup.md"""

# The paths come in as environment variables, so no character in them can break the script.
_MAKE_SHORTCUT = (
    "$ErrorActionPreference = 'Stop';"
    "$l = (New-Object -ComObject WScript.Shell).CreateShortcut($env:FLTUNE_LINK);"
    "$l.TargetPath = $env:FLTUNE_TARGET; $l.WorkingDirectory = $env:FLTUNE_HOME;"
    "$l.IconLocation = $env:FLTUNE_ICON;"
    "$l.Description = 'Shows whether FL Studio is ready for your AI app'; $l.Save()"
)


def status_exe(prefix: Optional[Path] = None) -> Optional[Path]:
    """The status window's program, if this install is one that stays put.

    `uvx` runs from a cache that uv may empty, so a shortcut to it would break."""
    prefix = Path(prefix or sys.prefix)
    if "archive-v0" in prefix.parts:
        return None
    path = prefix / "Scripts" / "fltune-status.exe"
    return path if path.is_file() else None


def add_shortcut(target: Path, folder: Path) -> Path:
    link = folder / SHORTCUT
    powershell = Path(os.environ["SystemRoot"]) / "System32" / "WindowsPowerShell" / "v1.0" / "powershell.exe"
    subprocess.run(
        [str(powershell), "-NoProfile", "-NonInteractive", "-Command", _MAKE_SHORTCUT],
        env={**os.environ, "FLTUNE_LINK": str(link), "FLTUNE_TARGET": str(target),
             "FLTUNE_HOME": str(target.parent), "FLTUNE_ICON": str(ICON)},
        check=True, capture_output=True, timeout=60)
    return link


def _run_on_mac(bridge_dir: Path) -> int:
    from fltune import mac, piano_roll
    try:
        status.install_script(bridge_dir)
        # FL's menu has to show the notes script before it is used the first time.
        scripts = piano_roll.scripts_dir(bridge_dir)
        scripts.mkdir(parents=True, exist_ok=True)
        (scripts / f"{piano_roll.SCRIPT_NAME}.pyscript").write_text(piano_roll.IDLE, encoding="ascii")
    except OSError as exc:
        print(f"The FL Studio scripts weren't installed: {exc}", file=sys.stderr)
        return 1
    print(f"Installed the FL Studio script: {bridge_dir / status.SCRIPT_NAME}")
    print(mac.NEXT_STEPS)
    return 0


def run(bridge_dir: Optional[Path] = None, start_menu: Optional[Path] = None) -> int:
    """Returns the exit code."""
    bridge_dir = bridge_dir or FLClient().bridge_dir
    if sys.platform == "darwin":
        return _run_on_mac(bridge_dir)
    start_menu = start_menu or Path(os.environ["APPDATA"]) / "Microsoft" / "Windows" / "Start Menu" / "Programs"
    try:
        status.install_script(bridge_dir)
    except OSError as exc:
        print(f"The FL Studio script wasn't installed: {exc}", file=sys.stderr)
        return 1
    print(f"Installed the FL Studio script: {bridge_dir / status.SCRIPT_NAME}")
    target = status_exe()
    if target:
        try:
            add_shortcut(target, start_menu)
            print("Added 'FL Tune Support' to the Start menu.")
        except (OSError, subprocess.SubprocessError) as exc:
            print(f"Could not add the Start menu shortcut: {exc}", file=sys.stderr)
    print(NEXT_STEPS)
    return 0
