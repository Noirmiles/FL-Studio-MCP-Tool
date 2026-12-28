"""The status window, with made-up check results and no real FL Studio."""
import time
import tkinter as tk

import pytest

from fltune import status, status_window
from fltune.status import BAD, OK, WAIT, Check


class FakeChecker:
    def __init__(self, checks):
        self.checks, self.closed, self.runs = checks, False, 0

    def run(self):
        self.runs += 1
        if isinstance(self.checks, Exception):
            raise self.checks
        return self.checks

    def close(self):
        self.closed = True


@pytest.fixture
def root():
    for attempt in range(4):        # Windows sometimes fails to read one of Tk's files
        try:
            window = tk.Tk()
            break
        except tk.TclError as exc:
            problem = exc
            time.sleep(0.2)
    else:
        pytest.skip(f"no display: {problem}")
    window.withdraw()
    yield window
    try:
        window.destroy()
    except tk.TclError:
        pass        # the test closed it


def checks(*states):
    return [Check(f"Check {i}", s, "Detail", "Fix" if s == BAD else "", "help_port" if s == BAD else "")
            for i, s in enumerate(states)]


def pump(root, until):
    end = time.monotonic() + 5
    while not until() and time.monotonic() < end:
        root.update()
        time.sleep(0.01)
    assert until()


def test_shows_results_and_buttons(root, monkeypatch):
    opened = []
    monkeypatch.setattr(status_window.webbrowser, "open", opened.append)
    checker = FakeChecker(checks(OK, BAD, OK, WAIT, WAIT, WAIT, WAIT, WAIT))
    window = status_window.StatusWindow(root, checker, dark=True)
    window.start()
    pump(root, lambda: window.summary["text"] == "1 thing to fix")
    assert [bool(r.button.grid_info()) for r in window.rows] == [False, True] + [False] * 6
    runs = checker.runs
    window.rows[1].button.invoke()
    assert opened == [status_window.LINKS["help_port"]]
    pump(root, lambda: checker.runs > runs)     # checks again right away
    window.close()
    assert checker.closed


def test_setup_opens_only_when_something_is_wrong(root):
    window = status_window.StatusWindow(root, FakeChecker([]), dark=True)

    def shown():
        return [bool(row.frame.winfo_manager()) for row in window.rows]
    fine, broken = checks(*[OK] * 8), checks(BAD, *[OK] * 7)
    window.show(fine, "")
    assert shown() == [False] * 5 + [True] * 3 and window.setup.detail["text"] == "Detail"
    window.show(broken, "")
    assert all(shown()) and "One part" in window.setup.detail["text"]
    window.fold()
    window.show(broken, "")                 # the next check leaves it how the user wants it
    assert shown() == [False] * 5 + [True] * 3
    window.show(fine, "")
    window.fold()
    window.show(fine, "")
    assert all(shown())


@pytest.mark.parametrize("away, opened", [(False, 1), (True, 0)])
def test_a_row_opens_on_release_unless_the_mouse_moved_away(root, monkeypatch, away, opened):
    window = status_window.StatusWindow(root, FakeChecker([]), dark=False)
    rows = checks(*[OK] * 8)
    rows[5] = Check("Your plugins", OK, "2 effects", "See list", "show_plugins")
    window.show(rows, "")
    root.update()
    asked = []
    monkeypatch.setattr(window, "act", asked.append)
    row, look = window.rows[5], window.look
    event = type("Event", (), {"x_root": row.frame.winfo_rootx() + (-50 if away else 0),
                               "y_root": row.frame.winfo_rooty()})
    row._paint(True)
    assert row.title["bg"] == look.colors["press"]
    row._release(event)
    assert row.title["bg"] == look.colors["card"] and len(asked) == opened


def test_text_can_be_read_on_every_surface():
    from fltune import look

    def light(color):
        parts = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        return sum(w * (p / 12.92 if p <= 0.04045 else ((p + 0.055) / 1.055) ** 2.4)
                   for w, p in zip((0.2126, 0.7152, 0.0722), parts))

    def contrast(a, b):
        high, low = sorted((light(a), light(b)), reverse=True)
        return (high + 0.05) / (low + 0.05)
    for c in (look.LIGHT, look.DARK):
        pairs = [("text", b) for b in ("bg", "card", "press", "button", "button_over", "button_press", "pick")]
        pairs += [("soft", b) for b in ("bg", "card", "press")]
        pairs += [("on_main", b) for b in ("main", "main_over", "main_press")]
        assert not [(a, b, round(contrast(c[a], c[b]), 1)) for a, b in pairs if contrast(c[a], c[b]) < 4.5]


def test_a_crashing_check_is_shown_and_not_fatal(root):
    checker = FakeChecker(RuntimeError("no MIDI"))
    window = status_window.StatusWindow(root, checker, dark=False)
    window.start()
    pump(root, lambda: window.summary["text"] == "Couldn't run the checks")
    checker.checks = checks(*[OK] * 8)
    window.watcher.check_now()
    pump(root, lambda: window.summary["text"] == "Ready to mix")
    window.close()


def test_install_error_is_explained(root, monkeypatch):
    shown = []
    monkeypatch.setattr(status_window.messagebox, "showerror", lambda *a, **k: shown.append(a[1]))

    def fail(folder):
        raise OSError("Open FL Studio once")
    monkeypatch.setattr(status, "install_script", fail)
    checker = FakeChecker(checks(*[OK] * 8))
    checker.client = type("Client", (), {"bridge_dir": None})()
    status_window.StatusWindow(root, checker, dark=False).act("install_script")
    assert shown == ["Open FL Studio once"]


def test_error_report_goes_to_the_clipboard(root, tmp_path):
    checker = FakeChecker(checks(*[OK] * 8))
    checker.client = type("Client", (), {"bridge_dir": tmp_path})()
    window = status_window.StatusWindow(root, checker, dark=False)
    window.show(checks(*[OK] * 8), "Ready")
    window.report_button.invoke()
    text = root.clipboard_get()
    assert text.startswith("FL Tune Support: ") and text.count(": ok") == 8
    assert window.report_button["text"] == "Copied"


def test_every_action_is_handled():
    import inspect
    import re
    used = set(re.findall(r'"((?:help|get|open|install|show)_\w+)"\)', inspect.getsource(status)))
    assert used and used <= set(status_window.LINKS) | {"open_loopmidi", "install_script", "show_plugins", "show_research"}


def test_plugin_list_sorts_by_job_and_rescans(root, tmp_path):
    from fltune.plugin_library import PluginLibrary
    from tests.fake_plugin_database import add_plugin
    add_plugin(tmp_path, "RX 12 De-click", vendor="iZotope")
    add_plugin(tmp_path, "Sytrus", kind="Generators", folder="Fruity")
    checker = FakeChecker(checks(*[OK] * 8))
    checker.library = PluginLibrary(tmp_path)
    window = status_window.StatusWindow(root, checker, dark=True)
    shown = status_window.PluginList(window, checker.library)

    def rows(parent=""):
        return {shown.tree.item(i, "text"): rows(i) for i in shown.tree.get_children(parent)}
    assert rows() == {"Effects (1)": {"Click removal (1)": {"RX 12 De-click": {}}},
                      "Instruments (1)": {"Synthesizer (1)": {"Sytrus": {}}}}
    add_plugin(tmp_path, "Zzz Unknown")
    shown.rescan()
    assert rows()["Effects (2)"]["Not sorted (1)"] == {"Zzz Unknown": {}}


def test_research_window_imports_and_removes(root, tmp_path, monkeypatch):
    monkeypatch.setenv("FLTUNE_NOTES_DIR", str(tmp_path / "mine"))
    vault, told = tmp_path / "vault", []
    vault.mkdir()
    (vault / "a.md").write_text("## x\ny")
    (vault / "b.pdf").write_bytes(b"x")
    for name in ("showerror", "showinfo"):
        monkeypatch.setattr(status_window.messagebox, name, lambda *a, **k: told.append(a[1]))
    monkeypatch.setattr(status_window.filedialog, "askdirectory", lambda **k: str(vault))
    window = status_window.StatusWindow(root, FakeChecker(checks(*[OK] * 8)), dark=True)
    shown = status_window.ResearchList(window)

    def rows():
        return [shown.tree.item(i, "values")[0] for i in shown.tree.get_children()]
    pump(root, lambda: rows() == ["None yet"])
    shown.choose()
    pump(root, lambda: len(rows()) == 2 and rows()[1] == "1 note, 1 can't be read")
    shown.remove()
    shown.tree.selection_set("0")
    root.update()
    assert not shown.stop.winfo_manager()       # the user's own folder always counts
    shown.remove()
    assert ["Select a folder" in told[0], "your own notes" in told[1]] == [True, True]
    shown.tree.selection_set("1")
    root.update()
    assert shown.stop.winfo_manager()
    shown.stop.invoke()
    pump(root, lambda: len(rows()) == 1)
    assert (vault / "a.md").exists()
    monkeypatch.setattr(status_window.filedialog, "askdirectory", lambda **k: str(tmp_path / "gone"))
    shown.choose()
    assert "nothing at" in told[2]
    kept = []
    monkeypatch.setattr(shown.top, "clipboard_clear", lambda: None)     # not the real one
    monkeypatch.setattr(shown.top, "clipboard_append", kept.append)
    shown.copy.invoke()
    assert "## Go-to plugins" in kept[0] and "de-esser" in kept[0] and "Copied" in shown.copy.cget("text")

def test_the_download_has_every_file_the_window_reads():
    from pathlib import Path
    build = (Path(__file__).parents[1] / "tools" / "build_status_app.ps1").read_text(encoding="utf-8")
    for name in ("device_fltune.py", "fltune.ico", "plugin_jobs.json", "go_to.json", "gear.json",
                 "research_template.md"):
        assert f"\\{name}');" in build, name
