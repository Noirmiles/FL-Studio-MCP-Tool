"""Reads and writes piano-roll notes.

FL Studio's controller scripts can't reach notes, but its piano-roll scripts
can. So each request writes a small piano-roll script and has FL run it from
the piano roll's own menu. The keys are posted to that menu's window, so FL can
stay in the background and the mouse and keyboard are left alone.

The script sends the notes back through a file. FL Studio 21 gives piano-roll
scripts no file access; there the notes come back through FL's hint bar.
"""
from __future__ import annotations

import re
import time
import uuid
from dataclasses import astuple, dataclass, fields
from pathlib import Path
from typing import Optional

from fltune.fl_client import FLClient, FLClientError
from fltune.plugin_adder import PickerWindow
from fltune.status import process_path

SCRIPT_NAME = "FL Tune Support"
MAX_NOTES = 2000
_KEY = SCRIPT_NAME[0]           # the menu jumps to the next name with this letter
_SYSTEM_SCRIPTS = Path("System", "Config", "Piano roll scripts")
IDLE = ('"""FL Tune Support puts notes here for a moment when your AI app writes them.\n'
         'Running it by hand does nothing."""\n')
_NOTE_NAMES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")

_SCRIPT = '''\
import flpianoroll as flp
score = flp.score
FIELDS = %(fields)r
NOTES = %(notes)s
if NOTES is not None:
    notes = []
    for row in NOTES:
        note = flp.Note()
        for field, value in zip(FIELDS, row):
            if value is not None and hasattr(note, field):      # FL 21 has no "repeats"
                setattr(note, field, value)
        notes.append(note)
    score.clearNotes(True)      # only now, so an error above leaves the old notes
    for note in notes:
        score.addNote(note)

def text(note):
    values = [getattr(note, field, 0) for field in FIELDS]
    return ",".join("%%.6g" %% v if isinstance(v, float) else str(int(v)) for v in values)

reply = "%(token)s|%%d|%%s|end" %% (score.PPQ, ";".join([text(score.getNote(i)) for i in range(score.noteCount)]))
try:
    file = open(%(path)s, "w")
except NameError:
    flp.Utils.ProgressMsg(reply, 1, 2)
else:
    with file:
        file.write(reply)
'''


class PianoRollError(Exception):
    """Says what went wrong and what is in the project now."""


@dataclass(frozen=True)
class Note:
    """One note, with FL's own field names. Times are in ticks; None keeps FL's default."""
    number: int
    time: int
    length: int
    velocity: Optional[float] = None
    pan: Optional[float] = None
    release: Optional[float] = None
    color: Optional[int] = None
    fcut: Optional[float] = None
    fres: Optional[float] = None
    pitchofs: Optional[int] = None
    slide: Optional[bool] = None
    porta: Optional[bool] = None
    muted: Optional[bool] = None
    group: Optional[int] = None
    repeats: Optional[int] = None


_FIELDS = tuple(f.name for f in fields(Note))
_FLOATS = {"velocity", "pan", "release", "fcut", "fres"}
_BOOLS = {"slide", "porta", "muted"}


@dataclass(frozen=True)
class Score:
    ppq: int                    # ticks in one beat
    notes: tuple[Note, ...]
    pattern: int


def pitch_name(number: int) -> str:
    """As FL Studio shows it: 60 is C5."""
    return f"{_NOTE_NAMES[number % 12]}{number // 12}"


def pitch_number(pitch: int | str) -> int:
    """60, "60" or "C5" as a note number."""
    text = str(pitch).strip()
    number = None
    if re.fullmatch(r"\d+", text):
        number = int(text)
    else:
        found = re.fullmatch(r"([A-Ga-g])([#b]?)(\d+)", text)
        if found:
            letter, sign, octave = found.groups()
            number = _NOTE_NAMES.index(letter.upper()) + {"#": 1, "b": -1, "": 0}[sign] + 12 * int(octave)
    if number is None or not 0 <= number <= 127:
        raise ValueError(f'{pitch!r} is not a note. Use 0 to 127, or a name such as "C5" (middle C, 60) or "F#4"')
    return number


def parse_reply(reply: str, token: str) -> Optional[tuple[int, tuple[Note, ...]]]:
    """(ticks per beat, notes), or None if this isn't the whole reply to `token`."""
    if not reply.startswith(token + "|") or not reply.endswith("|end"):
        return None
    ppq, rows = reply[len(token) + 1:-len("|end")].split("|")
    notes = []
    for row in rows.split(";") if rows else []:
        values = [float(v) if name in _FLOATS else bool(int(v)) if name in _BOOLS else int(float(v))
                  for name, v in zip(_FIELDS, row.split(","), strict=True)]
        notes.append(Note(*values))
    return int(ppq), tuple(notes)


class RollWindow(PickerWindow):
    """FL Studio's pop-up menus and messages."""

    _MENU = "TQuickPopupMenuWindow"
    _SCRIPT_ERRORS = ("TMsgForm", "TScriptDialog")      # FL 2026, FL 21
    _MESSAGES = (*PickerWindow._MESSAGES, "TScriptDialog")
    _WM_CLOSE = 0x10
    DOWN, RIGHT = 0x28, 0x27

    def menu_open(self) -> bool:
        return self._find(self._MENU) is not None

    def press_menu(self, *keys: int) -> None:
        hwnd = self._find(self._MENU)
        for key in keys if hwnd else ():
            self._user32.PostMessageW(hwnd, self._WM_KEYDOWN, key, 1)
            self._user32.PostMessageW(hwnd, self._WM_KEYUP, key, 1 | 0b11 << 30)

    def close_message(self) -> None:
        for hwnd in filter(None, map(self._find, self._SCRIPT_ERRORS)):
            self._user32.PostMessageW(hwnd, self._WM_CLOSE, 0, 0)

    def system_scripts(self) -> Optional[Path]:
        """The folder of the scripts that came with the running FL Studio."""
        hwnd = self._find(self._MAIN)
        exe = process_path(self._pid(hwnd)) if hwnd else None
        return Path(exe).parent / _SYSTEM_SCRIPTS if exe else None


def scripts_dir(bridge_dir: Path) -> Path:
    """The user's piano-roll scripts, next to the Hardware folder our script is in."""
    return bridge_dir.parent.parent / "Piano roll scripts"


class PianoRoll:
    def __init__(self, client: FLClient, scripts: Optional[Path] = None,
                 window: Optional[RollWindow] = None, reply_timeout_s: float = 8.0, pace: float = 1.0) -> None:
        self._client = client
        self._scripts = scripts if scripts is not None else scripts_dir(client.bridge_dir)
        self._window = window if window is not None else RollWindow()
        self._timeout, self._pace = reply_timeout_s, pace

    def read(self, channel: int, name: str) -> Score:
        """The notes of a channel (counted from 0) in the selected pattern."""
        score = self._look(channel, name)
        if score is None:
            raise PianoRollError("FL Studio didn't send the notes back. Leave the mouse still for a "
                                 "moment and try again. Nothing was changed.")
        return score

    def _look(self, channel: int, name: str) -> Optional[Score]:
        for _ in range(3):      # FL 21's hint bar can show something else first
            score = self._run(channel, name, None)
            if score is not None:
                return score
        return None

    def write(self, channel: int, name: str, notes: list[Note] | tuple[Note, ...]) -> Score:
        """Replace all of the channel's notes in the selected pattern; gives what FL has now."""
        if len(notes) > MAX_NOTES:
            raise PianoRollError(f"{len(notes)} notes are too many for one channel; the most is {MAX_NOTES}. "
                                 "Nothing was changed.")
        score = self._run(channel, name, notes) or self._look(channel, name)
        if score is None:
            raise PianoRollError("FL Studio didn't confirm the notes. Read them back before trying again.")
        if sorted((n.number, n.time) for n in score.notes) != sorted((n.number, n.time) for n in notes):
            raise PianoRollError("FL Studio didn't take the notes. Read them back before trying again.")
        return score

    def _run(self, channel: int, name: str, notes) -> Optional[Score]:
        message = self._window.message()
        if message:
            raise PianoRollError(f"FL Studio is showing a message ({message}). Nothing was changed. Close it first.")
        token = "FLT" + uuid.uuid4().hex[:8]
        script = self._scripts / f"{SCRIPT_NAME}.pyscript"
        reply_file = self._scripts / f"{SCRIPT_NAME} {token}.txt"     # FL lets scripts write in this folder only
        rows = None if notes is None else [astuple(n) for n in notes]
        try:
            self._scripts.mkdir(parents=True, exist_ok=True)
            script.write_text(_SCRIPT % {"fields": _FIELDS, "notes": repr(rows), "token": token,
                                         "path": ascii(str(reply_file))}, encoding="ascii")
        except OSError as exc:
            raise PianoRollError(f"Couldn't write the piano-roll script: {exc}. Nothing was changed.") from exc
        try:
            pattern = self._client.open_piano_roll(channel, name)
            self._choose()
            found = self._reply(token, reply_file)
            return None if found is None else Score(*found, pattern)
        finally:
            for tidy in (lambda: script.write_text(IDLE, encoding="ascii"),
                         lambda: reply_file.unlink(missing_ok=True)):
                try:
                    tidy()
                except OSError:
                    pass

    def _choose(self) -> None:
        """Pick our script in the piano roll's menu, which opens at Tools."""
        self._client.open_piano_menu()
        if not self._until(self._window.menu_open, 3):
            raise PianoRollError("FL Studio's piano-roll menu didn't open. Nothing was changed. "
                                 "Make sure FL Studio isn't minimized, then try again.")
        time.sleep(0.1 * self._pace)
        self._window.press_menu(RollWindow.DOWN)
        # The first tool describes itself in the hint bar, which shows we're in the right menu.
        if not self._until(lambda: "riff" in self._client.get_hint().lower(), 1):
            self._close_menu()
            raise PianoRollError("FL Studio's piano-roll menu isn't the one expected. Nothing was changed. "
                                 "Leave the mouse still for a moment and try again.")
        self._window.press_menu(RollWindow.RIGHT, *[ord(_KEY)] * self._presses(), RollWindow.ENTER)
        if not self._client.over_midi:      # then there is no time to lose, see _hint_reply
            self._chosen()

    def _chosen(self) -> None:
        if not self._until(lambda: not self._window.menu_open(), 2):
            self._close_menu()
            raise PianoRollError("FL Studio's piano-roll menu didn't take the choice. Nothing was changed. Try again.")

    def _presses(self) -> int:
        """How often to press the letter: once, and once more for each script listed before ours."""
        names = {p.stem.lower() for folder in (self._scripts, self._window.system_scripts())
                 if folder is not None and folder.is_dir() for p in folder.glob("*.pyscript")}
        ours = SCRIPT_NAME.lower()
        return 1 + sum(n.startswith(_KEY.lower()) and n < ours for n in names)

    def _close_menu(self) -> None:
        for _ in range(4):
            if not self._window.menu_open():
                return
            self._window.press_menu(RollWindow.ESCAPE)
            time.sleep(0.1 * self._pace)

    def _reply(self, token: str, reply_file: Path) -> Optional[tuple[int, tuple[Note, ...]]]:
        if self._client.over_midi:      # FL 21 is the one without files
            return self._hint_reply(token)
        end = time.monotonic() + self._timeout * self._pace
        while time.monotonic() < end:
            self._refuse_message()
            try:
                reply = reply_file.read_text()
            except OSError:
                reply = ""
            found = parse_reply(reply, token)
            if found is not None:
                return found
            time.sleep(0.03)
        return None

    def _hint_reply(self, token: str) -> Optional[tuple[int, tuple[Note, ...]]]:
        """FL 21 shows the reply in its hint bar, and only for some 3 ms if the mouse rests on
        the piano roll. So ask without a pause: FL answers the next request right after the
        script, before it looks at the mouse again."""
        end = time.monotonic() + min(2.0, self._timeout) * self._pace
        while time.monotonic() < end:
            try:
                found = parse_reply(self._client.get_hint(), token)
            except FLClientError:
                break
            if found is not None:
                return found
        self._refuse_message()
        self._chosen()
        return None

    def _refuse_message(self) -> None:
        message = self._window.message()
        if message:             # FL is stuck until it is closed
            self._window.close_message()
            raise PianoRollError(f"FL Studio showed a message ({message}) while running the notes script. "
                                 "Read the notes back before trying again.")

    def _until(self, ready, seconds: float) -> bool:
        end = time.monotonic() + seconds * self._pace
        while not ready():
            if time.monotonic() > end:
                return False
            time.sleep(0.02)
        return True
