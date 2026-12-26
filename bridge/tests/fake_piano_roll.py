"""A piano roll that runs the script the app writes, the way FL Studio does."""
import builtins
import sys
import types
from pathlib import Path

from fltune.piano_roll import SCRIPT_NAME, RollWindow

FL21, FL2026 = "21", "2026"


class Note:
    def __init__(self):
        self.number, self.time, self.length = 60, 0, 0
        self.velocity, self.pan, self.release, self.fcut, self.fres = 0.8, 0.5, 0.5, 0.5, 0.5
        self.color = self.pitchofs = self.group = 0
        self.slide = self.porta = self.muted = False

    def __setattr__(self, field, value):
        if not isinstance(value, (int, float)):
            raise TypeError(field)
        super().__setattr__(field, value)


class Score:
    PPQ = 96

    def __init__(self, notes):
        self.notes = notes

    noteCount = property(lambda self: len(self.notes))

    def getNote(self, i):
        return self.notes[i]

    def addNote(self, note):
        self.notes.append(note)

    def clearNotes(self, everything=False):
        assert everything, "without True, FL only clears the selected notes"
        self.notes.clear()


class FakeRoll(RollWindow):
    def __init__(self, scripts: Path, version=FL2026):
        self.scripts, self.version = scripts, version
        self.scores: dict = {}      # (channel, pattern) -> notes
        self.ran: list = []
        self.pressed: list = []
        self.dialog = None
        self.after_run = lambda: None
        self.system = scripts.parent / "system scripts"
        self.system.mkdir(parents=True, exist_ok=True)
        for name in ("Arpeggiator", "Humanize"):
            (self.system / f"{name}.pyscript").write_text("pass")

    def notes(self, channel=0, pattern=1):
        return self.scores.setdefault((channel, pattern), [])

    # what the app sees
    def menu_open(self):
        return sys.modules["ui"].menu

    def message(self):
        return self.dialog

    def close_message(self):
        self.dialog = None

    def system_scripts(self):
        return self.system

    def press_menu(self, *keys):
        ui = sys.modules["ui"]
        listed = sorted({p.stem for d in (self.scripts, self.system) for p in d.glob("*.pyscript")}, key=str.lower)
        for key in keys:
            if key == self.DOWN:
                ui.hint, self.at = ui.first_tool, None
            elif key == self.RIGHT:
                self.at = -1
            elif key == self.ESCAPE:
                ui.menu = False
            elif key == self.ENTER:
                ui.menu = False
                self.run(listed[self.at])
            else:
                self.at = next(i for i in range(self.at + 1, len(listed)) if listed[i][0].upper() == chr(key))

    def run(self, name):
        self.ran.append(name)
        if name != SCRIPT_NAME:
            return
        flp = types.ModuleType("flpianoroll")
        flp.Note, ui = Note, sys.modules["ui"]
        flp.score = Score(self.notes(ui.channel, sys.modules["patterns"].patternNumber()))
        flp.Utils = types.SimpleNamespace(ProgressMsg=lambda text, *_: setattr(ui, "hint", text))
        allowed = dict(vars(builtins))
        if self.version == FL21:
            del allowed["open"]
        sys.modules["flpianoroll"] = flp
        try:
            exec((self.scripts / f"{name}.pyscript").read_text(), {"__builtins__": allowed})
        except Exception:  # noqa: BLE001
            self.dialog = "Error"
        finally:
            del sys.modules["flpianoroll"]
        self.after_run()
