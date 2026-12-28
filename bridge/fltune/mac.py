"""What is different on a Mac.

Everything FL Studio's scripting offers works the same there. Clicks in FL's menus
don't: they are made of Windows messages. Tools that need them say so instead of trying.
Nobody has run this in FL Studio on a real Mac yet; the tests run on one, without FL.
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path
from typing import Optional

from fltune.fl_client import FLClient
from fltune.piano_roll import PianoRoll, PianoRollError

WINDOWS = sys.platform == "win32"

# These click in FL's menus, find FL's windows or read a file through them.
WINDOWS_ONLY = frozenset({
    "add_effect", "add_instrument", "add_preset", "remove_effect", "remove_channel", "clone_channel", "sidechain",
    "get_playlist", "edit_playlist", "insert_bars", "edit_clips", "remove_bars", "add_sample", "place_audio",
    "automate", "get_automation", "edit_automation", "export_song", "export_project", "record", "look_at_fl",
})
NOT_YET = ("{} works only on Windows so far, so nothing was changed. On a Mac the user has to do this part in FL Studio "
           "by hand; mixing, plugin settings, steps, notes, patterns and measuring files work.")
INSTRUCTIONS = """
This is a Mac, where support is new. Not available here: """ + ", ".join(sorted(WINDOWS_ONLY)) + """.
Tell the user how to do those by hand in FL Studio, then go on with the rest.
"""
NO_PORT = ("The FLTune-Midi port was not found. In the Mac's Audio MIDI Setup app open Window > Show MIDI Studio, "
           "double-click IAC Driver, tick 'Device is online' and add a port named FLTune-Midi. Then restart FL Studio.")
NEXT_STEPS = """
Next steps:
  1. Open Audio MIDI Setup, then Window > Show MIDI Studio, and double-click IAC Driver.
     Tick 'Device is online' and add a port named FLTune-Midi.
  2. Restart FL Studio, then open Options > MIDI settings.
  3. Enable the FLTune-Midi input and set its Controller type to 'FLTune Support'.
  4. For notes: in the piano roll's menu choose Tools > Scripting > FL Tune Support once, and
     allow your AI app under System Settings > Privacy & Security > Accessibility.
  5. Connect your AI app.
Mac support is new. Full instructions: https://github.com/Noirmiles/FL-Studio-MCP-Tool/blob/main/docs/setup.md"""


class NoWindow:
    """Stands in for FL's windows where they can't be reached. Sees nothing and presses nothing."""

    def message(self) -> Optional[str]: return None
    def question(self, title: str = "") -> Optional[int]: return None
    def form(self, kind: str) -> Optional[int]: return None
    def is_open(self) -> bool: return False
    def menu_open(self) -> bool: return False
    def answer_ok(self) -> bool: return False
    def project_title(self) -> str: return ""
    def command_line(self) -> str: return ""
    def title(self, hwnd: Optional[int]) -> str: return ""
    def look(self, window: str) -> None: return None
    def close_message(self) -> None: pass
    def system_scripts(self) -> Optional[Path]: return None

    def running(self) -> bool:
        return subprocess.run(["pgrep", "-x", "OsxFL"], capture_output=True, timeout=5).returncode == 0


# FL calls Cmd+Opt+Y "run last script again". The key is given by its place, as layouts move letters.
_RUN_AGAIN = '''
tell application "System Events"
    set before to name of first process whose frontmost is true
    tell process "OsxFL" to set frontmost to true
    delay 0.2
    key code 16 using {command down, option down}
    delay 0.3
    set frontmost of process before to true
end tell'''


class MacPianoRoll(PianoRoll):
    """Has FL run our script again with its own shortcut, instead of picking it in the menu."""

    HELP = (" On a Mac, FL Studio runs the piano-roll script that was used last. Ask the user to open the piano roll's menu "
            "and choose Tools > Scripting > FL Tune Support once, then try again. If another script ran instead, undo that "
            "in FL Studio.")

    def __init__(self, client: FLClient, scripts: Optional[Path] = None, **options) -> None:
        super().__init__(client, scripts, window=NoWindow(), **options)

    def read(self, channel, name):
        try:
            return super().read(channel, name)
        except PianoRollError as exc:
            raise self._explained(exc) from exc

    def write(self, channel, name, notes):
        try:
            return super().write(channel, name, notes)
        except PianoRollError as exc:
            raise self._explained(exc) from exc

    def _explained(self, exc: PianoRollError) -> PianoRollError:
        return PianoRollError(str(exc) + self.HELP) if "didn't send" in str(exc) or "didn't confirm" in str(exc) else exc

    def _choose(self) -> None:
        try:
            done = subprocess.run(["osascript", "-e", _RUN_AGAIN], capture_output=True, text=True, timeout=10)
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise PianoRollError(f"The Mac didn't press FL Studio's shortcut: {exc}. Nothing was changed.") from exc
        if done.returncode:
            raise PianoRollError(
                "The Mac didn't let this tool press FL Studio's shortcut. Nothing was changed. Ask the user to allow the AI "
                "app under System Settings > Privacy & Security > Accessibility, then try again. "
                f"({' '.join(done.stderr.split())[:150]})")


def packs(applications: Path = Path("/Applications")) -> list[Path]:
    """The sounds inside each installed FL Studio, newest version first."""
    found = applications.glob("FL Studio*.app/Contents/Resources/FL/Data/Patches/Packs")

    def version(folder: Path) -> int:
        number = re.search(r"\d+", folder.parents[5].name)
        return int(number[0]) if number else 0
    return sorted((p for p in found if p.is_dir()), key=version, reverse=True)
