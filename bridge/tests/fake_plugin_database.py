"""FL Studio's plugin list on disk, and a picker that searches it as FL does."""
import difflib
import sys
from contextlib import contextmanager
from pathlib import Path

from fltune.plugin_adder import PickerWindow
from fltune.project_file import _events


def add_plugin(database: Path, name: str, kind="Effects", folder="VST3", vendor="", category="",
               favorite=False) -> Path:
    path = database / "Installed" / kind / folder / f"{name}.fst"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(name.encode())     # stands in for "loads this plugin"
    path.with_suffix(".nfo").write_text(
        f"ps_name={name}\nps_file_vendorname_0={vendor}\nps_file_category_0={category}\n", "utf-8")
    if favorite:
        mine = database / kind / "My folder" / f"{name}.fst"
        mine.parent.mkdir(parents=True, exist_ok=True)
        mine.write_bytes(name.encode())
    return path


def add_channel(name, kind):
    """As FL does it: undoable, and only clips of that kind are shown afterwards."""
    rack, plugins = sys.modules["channels"], sys.modules["plugins"]
    at = len(rack.names)
    rack.names.append(name)
    plugins._channel_plugins.append("")
    rack._kinds()[at] = kind
    if kind:
        rack.only = kind

    def back():
        del rack.names[at], plugins._channel_plugins[at], rack._kinds()[at]
    sys.modules["general"].did(back)


class FakePicker(PickerWindow):
    def __init__(self, database: Path) -> None:
        self.database = database
        self.typed = ""
        self.waiting_message = None
        self.after_enter = None         # replaces what Enter does
        self.active = "AI app"

    @property
    def ui(self):
        return sys.modules["ui"]

    def is_open(self):
        # The real FL ignores the request while another window is active.
        if self.active != "FL Studio":
            self.ui.picker = None
        return self.ui.picker is not None

    @contextmanager
    def in_front(self):
        before, self.active = self.active, "FL Studio"
        try:
            yield
        finally:
            self.active = before

    def message(self):
        return self.waiting_message

    stray = ""          # what the user types meanwhile, in a game or a document
    clean = False

    def start_clean(self):
        self.typed, self.clean = "", True

    def type(self, text):
        if not self.clean:
            text = self.stray + text
        self.typed += text

    def press(self, key):
        kind, self.ui.picker = self.ui.picker, None
        typed, self.typed = self.typed, ""
        if key != self.ENTER or self.stray and self.stray in typed:     # FL then finds nothing
            return
        if self.after_enter:
            self.after_enter()
            return
        root = self.database / ("Effects" if kind else "Generators")
        entries = {p.stem: p for p in root.rglob("*.fst")}
        closest = difflib.get_close_matches(typed, entries, n=1, cutoff=0)
        if closest:
            data = entries[closest[0]].read_bytes()
            if data.startswith(b"FLhd"):
                self.load_sound(data, closest[0])
            else:
                self.load(data.decode(), closest[0], kind)

    @staticmethod
    def load_sound(preset, shown):
        events, rack = dict(_events(preset, 22)), sys.modules["channels"]
        same = [n for n in rack.names if n.split(" #")[0].strip() == shown.strip()]
        add_channel(shown + (f" #{len(same) + 1}" if same else ""), events[21])
        rack.__dict__.setdefault("sounds", {})[len(rack.names) - 1] = events[196].decode("utf-16-le").rstrip("\0")

    @staticmethod
    def load(plugin, shown, is_effect):
        plugins, mixer = sys.modules["plugins"], sys.modules["mixer"]
        if not is_effect:
            sys.modules["channels"].names.append(shown)
            plugins._channel_plugins.append(plugin)
            return
        chain = plugins._chains.setdefault(mixer.trackNumber(), {})
        slot = next((s for s in range(10) if s not in chain), None)
        if slot is not None:
            chain[slot] = (plugin, 4)
            plugins._shown[mixer.trackNumber(), slot] = shown
